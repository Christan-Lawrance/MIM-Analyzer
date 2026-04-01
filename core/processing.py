import logging
logger = logging.getLogger(__name__)

import json, html
import shutil
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List
from docx import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
import traceback
import os

from utils.llm import LLM, Logger
from utils.files import generate_meeting_id, parse_filename
from utils.time import format_duration
from core.database import db_client
from config import Config
from prompts import Prompts


class TranscriptProcessor:
    @classmethod
    def initialize_folders(cls):
        try:
            BASE_DIR = Config.BASE_DIR
            logger.info(f"Base directory:{BASE_DIR}")
            BASE_DIR.mkdir(exist_ok=True)
        except Exception as e:
            logger.critical(f"Folder initialization failed: {e}", exc_info=True)
        return

    @staticmethod
    def normalize_to_1st_last(name: str) -> str:
        name = name.strip()
        if ',' in name:
            last, first = [part.strip()for part in name.split(',', 1)]
            return f"{first} {last}"
        return name

    @staticmethod
    def process_transcripts(files_to_process, selected_region, selected_account):
        report = []
        for transcript_file in files_to_process:
            entry = {"file_name": transcript_file.name}
            try:
                processed_status = TranscriptProcessor._process_single_file(transcript_file, selected_region, selected_account)
                if not processed_status.get("processed_status"):
                    entry["status"] = False
                else:
                    entry["status"] = True
                    entry["meeting_id"] = processed_status.get("meeting_id")
            except Exception as error:
                logger.error(f"Processing error for {transcript_file.name}: {error}", exc_info=True)
                entry["status"] = False
            finally:
                try:
                    if os.path.exists(transcript_file):
                        os.remove(transcript_file)
                        logger.info(f"Removed {transcript_file}")
                except Exception as error:
                    logger.error(f"Failed to remove {transcript_file}: {error}", exc_info=True)
            report.append(entry)
        return report

    @staticmethod
    def _process_single_file(file_path, selected_region, selected_account):
        processed = {"processed_status": False}
        try:
            logger.info(f"Starting processing for {file_path.name}")

            metadata = parse_filename(file_path.name)
            metadata.update({"region": selected_region, "account": selected_account})
            if not metadata.get("valid"):
                logger.warning(f"Filename invalid: {file_path.name} - {metadata.get('error')}")
                return processed


            doc = Document(file_path)
            full_text = "\n".join(p.text for p in doc.paragraphs).strip()
            if not full_text:
                logger.warning(f"Document empty: {file_path.name}")
                return processed

            lines = full_text.split("\n")
            analysis_result = TranscriptProcessor._analyze_transcript(lines)
            if not analysis_result:
                return processed

            text_chunks = TranscriptProcessor._chunk_text(full_text)
            if not text_chunks:
                logger.error("Chunking returned no text segments")
                return processed

            Logger.debug("============Check Point 1=================================")
            cleaned_segments = TranscriptProcessor._clean_chunks(text_chunks)
            if not cleaned_segments:
                logger.warning("No cleaned segments returned")
                return processed

            Logger.debug("============Check Point 2=================================")
            raw_insights = TranscriptProcessor._generate_insights(cleaned_segments)
            if not raw_insights:
                logger.warning("LLM returned empty insights, exiting the process...")
                return processed

            Logger.debug("============Check Point 3=================================")
            final_insights = TranscriptProcessor._finalize_insights(raw_insights)
            if not final_insights:
                logger.warning("Final insights empty, exiting the process...")
                return processed

            Logger.debug("============Check Point 4=================================")
            contribution_summary, participants_engagement = TranscriptProcessor._analyze_behavior(
                cleaned_segments, analysis_result.get("speaking_durations", {}), analysis_result.get('participants', [])
            )
            if not contribution_summary:
                logger.warning("Contribution summary empty, exiting the process...")
                return processed

            Logger.debug("============Check Point 5=================================")
            mim_score = TranscriptProcessor._score_mim(final_insights, contribution_summary, analysis_result)
            if not mim_score:
                logger.warning("MIM Score empty, exiting the process...")
                return processed

            meeting_id = generate_meeting_id()
            db_record = {
                **metadata,
                **final_insights,
                "meeting_id": meeting_id,
                "participants": analysis_result.get('participants', []),
                "total_participants": len(analysis_result.get('participants', [])),
                "meeting_duration": analysis_result.get('total_duration', '0s'),
                "participants_involvement": contribution_summary,
                "processed_timestamp": datetime.now().isoformat(),
                "mim_score" : mim_score,
                "participants_engagement": participants_engagement
            }

            try:
                primary_doc = {
                    "meeting_id": meeting_id,
                    "date": metadata.get("date"),
                    "region": metadata.get("region"),
                    "account": metadata.get("account"),
                    "incident_number": metadata.get("incident_number"),
                    "incident_category": final_insights.get("incident_category"),
                    "problem_statement": final_insights.get("problem_statement"),
                    "discussion_initiator": final_insights.get("discussion_initiator"),
                    "processed_date": datetime.now().strftime("%d-%m-%Y"),
                    "final_mim_score":mim_score.get("final_score")
                }
                db_client.primary.insert_one(primary_doc)
            except Exception as error:
                logger.error(f"Primary DB insertion failed: {error}", exc_info=True)
                return processed

            try:
                db_client.secondary.insert_one(db_record)
                processed.update({"processed_status": True, "meeting_id": meeting_id})
                logger.info(f"Successfully inserted records for {file_path.name}")
            except Exception as error:
                logger.error(f"Secondary DB insertion failed: {error}", exc_info=True)

        except Exception as error:
            logger.error(f"Unexpected failure for {file_path.name}: {error}", exc_info=True)
        return processed

    @staticmethod
    def _delete_old_records(meta):
        logger.info("entered delete old records...")
        delete_records = False
        try:

            primary_result = db_client.primary.delete_one({
                'incident_number': meta['incident_number'],
                'date': meta['date'],
                'region': meta['region'],
                'account': meta['account'],
            })
            logger.info(f"Deleted {primary_result.deleted_count} old primary record(s)")

            secondary_result = db_client.secondary.delete_one({
                'incident_number': meta['incident_number'],
                'date': meta['date'],
                'region': meta['region'],
                'account': meta['account'],
            })
            logger.info(f"Deleted {secondary_result.deleted_count} old secondary record(s)")

            delete_records = True
        except Exception as error:
            logger.error(f"Failed to delete old record(s): {error}")

        return delete_records

    @staticmethod
    def _analyze_transcript(lines):
        logger.info("entered analyze transcripts...")
        try:
            ts_pattern = re.compile(r"(\d{1,2}:\d{1,2}(?::\d{1,2})?)$")
            total, speakers, active = 0, set(), {}
            prev_speaker, prev_time = None, 0

            for line in lines:
                match = ts_pattern.search(line.strip())
                if match:
                    time_str = match.group(1)
                    speaker = line[:match.start()].strip()
                    if not speaker:
                        continue
                    cur_time = TranscriptProcessor._to_seconds(time_str)
                    total = cur_time
                    speakers.add(speaker)
                    if prev_speaker:
                        active[prev_speaker] = active.get(prev_speaker, 0) + (cur_time - prev_time)
                    prev_speaker, prev_time = speaker, cur_time

            if prev_speaker:
                active[prev_speaker] = active.get(prev_speaker, 0) + 30

            # firstname lastname
            speakers = list(speakers)
            for speaker in speakers:
                speaker = TranscriptProcessor.normalize_to_1st_last(speaker)

            return {
                'total_duration': format_duration(total),
                'participants': speakers,
                'speaking_durations': {s: format_duration(t) for s, t in active.items()}
            }
        except Exception as e:
            logger.error(f"Transcript analysis failed: {e}", exc_info=True)
            return {}

    @staticmethod
    def _to_seconds(timestamp: str) -> int:
        total = 0
        try:
            parts = list(map(int, timestamp.split(':')))
            for part in parts:
                total = total * 60 + part
        except Exception as error:
            logger.warning(f"Invalid timestamp '{timestamp}': {error}")
        return total

    @staticmethod
    def _chunk_text(content: str, chunk_size: int = 1024, overlap: int = 256) -> List[str]:
        logger.info("entered chunk text...")
        segments = []
        try:
            splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size, chunk_overlap=overlap, separators=["\n\n", "\n", " "]
            )
            segments = splitter.split_text(content)
        except Exception as error:
            logger.error(f"_chunk_text error: {error}", exc_info=True)

        logger.info(f"length of chunks: {len(segments)}")
        Logger.debug(f"Total no. of chunks: {len(segments)}")
        return segments

    @staticmethod
    def _clean_chunks(segments):
        logger.info("entered clean chunks...")
        cleaned_list = []
        last_cleaned = ""

        for idx, seg in enumerate(segments):
            try:
                prompt = Prompts.CLEAN_TRANSCRIPT.replace("#cleaned_transcript#", last_cleaned)
                prompt = prompt.replace("#next_part#", seg)
                response = LLM.execute(prompt)
                response = html.unescape(response)

                # Attempt to fix common JSON issues
                if response:
                    try:
                        # Remove trailing backslashes
                        response = response.rstrip("\\")
                        
                        data = json.loads(response) if response else {}
                    except json.JSONDecodeError as json_error:
                        logger.error(f"JSON decode error at chunk {idx}: {json_error}")
                        logger.error(f"Malformed response: {response}")
                        continue
                else:
                    data = {}

                cleaned_text = data.get("cleaned_transcript", "")
                if not cleaned_text:
                    logger.debug(f"LLM returned empty cleaned_transcript at chunk {idx} - Moving to next CHUNK...")
                    continue

                last_cleaned = cleaned_text
                cleaned_list.append(cleaned_text)

            except Exception as error:
                logger.error(f"_clean_chunks failed at chunk {idx}: {error}", exc_info=True)
                logger.error(f"failed chunk llm response: {response}")

        return cleaned_list



    @staticmethod
    def _score_mim(final_insights, contribution_summary, analysis_result):
        Logger.debug(f"============Check Point 5, SCORING-START=================================")
        logger.info("entered MIM Scoring...")
        participants_contributions = [participant['summary_of_discussions'] for participant in contribution_summary]
        score_input = {
            "participants_contributions": participants_contributions,
            "discussion_effectiveness" : final_insights.get("discussion_effectiveness"),
            "solutions_quality" : final_insights.get("solutions_quality"),
            "solution_alignment" : final_insights.get("solution_alignment"),
            "agenda_alignment" : final_insights.get("agenda_alignment")
        }
        total_participants = len(analysis_result.get('participants', []))
        print(total_participants)

        mim_score_analysis = {}
        Logger.debug("SENDING SCORE PROMPT TO LLM")
        try:
            resp = LLM.execute(
                Prompts.MIM_SCORING.replace(
                    "<discussion_details>", json.dumps(score_input)
                )
            )
            mim_score_analysis = json.loads(resp) if resp else {}
            Logger.debug("ENDING... SCORE PROMPT TO LLM")
            # print(mim_score_analysis)

            if not mim_score_analysis:
                Logger.debug(f"============Check Point 5, SCORING-END1=================================")
                logger.warning("LLM returned empty final insights")
                return {}


            explanation = mim_score_analysis.get("final_score_explanation", "")

            if total_participants > 10:
                final_score = float(mim_score_analysis.get("final_score", 0)) - 1
                mim_score_analysis.update({
                "malus_point": "-1",
                "final_score": str(final_score),
                "final_score_explanation": explanation + " More than ten participants joined the discussion; hence, a malus point was applied."
                })
            else:
                mim_score_analysis.update({
                "malus_point": "0",
                "final_score_explanation": explanation + " Ten or fewer participants were involved in the discussion; therefore, no malus point was applied."
                })

            print(mim_score_analysis)
            Logger.debug(f"============Check Point 5, SCORING-END=================================")
            return mim_score_analysis

        except Exception as e:
            Logger.debug(f"============Check Point 5, SCORING-END-EXCEPTION=================================")
            logger.error(f"Scoring MIM Call failed: {e}", exc_info=True)
            return {}


    @staticmethod
    def _generate_insights(cleaned_list):
        logger.info("entered generate insights...")
        generated_insights = {}
        try:
            for idx, seg in enumerate(cleaned_list):
                try:
                    context = json.dumps(generated_insights).replace("\u2014", "-") if generated_insights else "This is the first chunk so no insights available"
                    Logger.debug(f"============Check Point 2, Index {idx}, START=================================")
                    prompt = Prompts.RECURSIVE_INSIGHT_PROMPT.replace(
                        "<insights_extracted_so_far>", context
                    ).replace("<meeting_transcript_chunk>", seg)
                    Logger.debug(f"=====Prompt===========")
                    Logger.debug(f"{prompt}")
                    response = LLM.execute(prompt)
                    
                    # Skip this chunk if content filter blocked it, but continue processing
                    if not response or response.strip() == "":
                        logger.warning(f"LLM returned empty response at segment {idx} (likely content filter), using previous insights and continuing...")
                        continue
                        
                    response = html.unescape(response)
                    
                    try:
                        data = json.loads(response) if response else {}
                    except json.JSONDecodeError as json_error:
                        logger.error(f"JSON parsing failed at segment {idx}: {json_error}")
                        logger.error(f"Malformed LLM response: {response[:500]}...")
                        logger.warning(f"Skipping segment {idx} and continuing with previous insights...")
                        continue
                    
                    if not data:
                        logger.warning(f"LLM returned empty insights at segment {idx}, continuing with previous insights...")
                        continue
                    Logger.debug(f"============Check Point 2, Index {idx}, END=================================")
                    generated_insights = data
                    # for k, v in data.items():
                    #     if k == "discussion_initiator":
                    #         if k not in generated_insights:
                    #             generated_insights[k] = v
                    #         continue

                    #     if isinstance(v, list):
                    #         generated_insights.setdefault(k, []).extend(v)
                    #     else:
                    #         generated_insights.setdefault(k, []).append(v)
                except Exception as chunk_error:
                    logger.error(f"Error processing segment {idx}: {chunk_error}", exc_info=True)
                    logger.warning(f"Skipping segment {idx} and continuing...")
                    continue
        except Exception as error:
            logger.error(f"_generate_insights failed critically: {error}", exc_info=True)
            return {}
        
        # Final check: if no insights were generated from any chunk, return empty
        if not generated_insights:
            logger.warning("No insights were generated from any chunks (all may have been filtered or failed)")
            return {}
            
        Logger.debug(f"----------Final Generated Insights-----------\n{generated_insights}")
        return generated_insights

    @staticmethod
    def _finalize_insights(raw_insights):
        logger.info("entered finalize insights...")
        final_results = {}
        try:
            response = LLM.execute(
                Prompts.IMPROVED_INSIGHT_PROMPT.replace(
                    "<aggregated_insights>", json.dumps(raw_insights).replace("\u2014", "-")
                )
            )
            response = html.unescape(response)
            final_results = json.loads(response) if response else {}
            if not final_results:
                logger.warning("LLM returned empty final insights")
        except Exception as error:
            logger.error(f"_finalize_insights failed: {error}", exc_info=True)
        Logger.debug(f"----------Summarized final_results-----------\n{final_results}")
        return final_results

    @staticmethod
    def _analyze_behavior(cleaned_list, durations, valid_participants):
        logger.info("entered analyze behavior...")
        behavior_map = {}
        summary_list = []
        only_participant_summaries = []
        participants_engagement = {
                "active": [],
                "passive": []
            }
        try:
            for idx, seg in enumerate(cleaned_list):
                Logger.debug(f"============Check Point 4, Index {idx}, START=================================")
                response = LLM.execute(
                    Prompts.BEHAVIOURAL_ANALYSIS.replace("<meeting_transcript_chunk>", seg)
                )
                response = html.unescape(response)
                data = json.loads(response) if response else {}
                Logger.debug(f"----------------Behaviour------------------------------")
                Logger.debug(data)
                if not data:
                    logger.warning(f"LLM returned empty behavior at segment {idx}")
                    continue
                Logger.debug(f"============Check Point 4, Index {idx}, END=================================")
                for name, traits in data.items():
                    behavior_map.setdefault(name.strip(), []).append(traits)

            for participant, traits_list in behavior_map.items():
                Logger.debug(f"============Check Point 4, {participant}, START=================================")
                resp = LLM.execute(
                    Prompts.SUMMARIZE_BEHAVIOUR.replace("<participant_name>", participant)
                    .replace("<discussion_summary>", json.dumps(traits_list))
                )
                Logger.debug(f"============Check Point 4, {participant}, END=================================")
                summary = json.loads(resp) if resp else {}
                if summary.get("contribution_type", summary.get("behaviour", "")).lower() != "n/a":
                    entry = {"participant_name": participant, **summary}
                    entry["speaking_duration"] = durations.get(participant, "0s")
                    summary_list.append(entry)


            # Active/Passive Participants
            for person in summary_list:
                name = person['participant_name']
                if name != "Unknown Participant":
                    engagement = person.pop('engagement', '').strip().lower()
                    if engagement == 'active':
                        participants_engagement['active'].append(name)
                    elif engagement == 'passive':
                        participants_engagement['passive'].append(name)
            # print(participants_engagement)



            for entry in summary_list:
                entry["participant_name"] =  TranscriptProcessor.normalize_to_1st_last(entry["participant_name"])

            only_participant_summaries = [
                entry for entry in summary_list
                if entry["participant_name"] != "Unknown Participant"
            ]

        except Exception as error:
            logger.error(f"_analyze_behavior failed: {error}", exc_info=True)
        Logger.debug(f"----------------Behaviour Summary------------------------------")
        Logger.debug(only_participant_summaries)
        Logger.debug(f"----------------Participants Engagements------------------------------")
        Logger.debug(participants_engagement)
        return only_participant_summaries, participants_engagement

