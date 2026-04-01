import logging
import json
from datetime import datetime, timedelta
from utils.time import parse_date
from utils.llm import LLM
from core.database import db_client
from prompts import Prompts

logger = logging.getLogger(__name__)

class InsightService:
    @staticmethod
    def filter_incidents(region=None, from_date=None, to_date=None, query_search=None):
        result = {
            "pri_ins": dict(),
            "region_stats": dict()
        }

        try:
            db = db_client
            conditions = []

            # Region filter
            if region:
                logger.info(f"Applying region filter: {region}")
                conditions.append({"region": region})

            # Date range filter
            if from_date or to_date:
                try:
                    from_date_obj = parse_date(from_date) if from_date else None
                    to_date_obj = parse_date(to_date) if to_date else None

                    if from_date_obj and to_date_obj:
                        if from_date_obj < to_date_obj:
                            date_list = []
                            current_date = from_date_obj
                            while current_date <= to_date_obj:
                                date_list.append(current_date.strftime("%d-%m-%Y"))
                                current_date += timedelta(days=1)
                            conditions.append({"date": {"$in": date_list}})
                            logger.info(f"Applied date range: {from_date_obj} to {to_date_obj}")
                        else:
                            return result
                    elif from_date_obj:
                        conditions.append({"date": from_date_obj.strftime("%d-%m-%Y")})
                        logger.info(f"Applied single date filter: {from_date_obj}")
                except Exception as e:
                    logger.error(f"Date parsing error: {str(e)}", exc_info=True)

            user_query = {}
            if query_search:
                try:
                    logger.info(f"Processing user query: {query_search}")
                    prompt = Prompts.USER_QUERY_PROMPT.replace("<user_query>", query_search)
                    response = LLM.execute(prompt)

                    user_query = json.loads(response)
                    logger.info(f"User query parsed: {user_query}")
                except Exception as e:
                    logger.error(f"LLM query processing error: {str(e)}", exc_info=True)

            query = {"$and": conditions} if conditions else {}
            meetings = list(db.primary.find(query))
            meeting_ids = [m["meeting_id"] for m in meetings]
            logger.info(f"Found {len(meeting_ids)} matching meetings before LLM filtering")

            search_criteria = []
            if user_query.get("problem_desc"):
                search_criteria.append({"problem_desc": user_query["problem_desc"]})
            if user_query.get("additional_info"):
                search_criteria.append({"additional_info": user_query["additional_info"]})

            if search_criteria:
                filtered_meeting_ids = []
                batch_size = 3
                for i in range(0, len(meetings), batch_size):
                    batch = meetings[i:i + batch_size]
                    try:
                        prompt = Prompts.RELEVANT_MEETINGS.replace(
                            "#meeting_descriptions#", str(batch)
                        ).replace(
                            "#search_criteria#", str(search_criteria)
                        )
                        search_llm_response = LLM.execute(prompt)
                        if not search_llm_response:
                            return result
                        search_response = json.loads(search_llm_response)
                        ids = search_response.get("meeting_ids", [])
                        logger.info(f"LLM returned {len(ids)} meeting_ids for batch {i//batch_size + 1}")
                        filtered_meeting_ids.extend(ids)
                    except Exception as e:
                        logger.error(f"LLM batch processing error: {str(e)}", exc_info=True)
                meeting_ids = filtered_meeting_ids

            pri_ins = list(db.primary.find({"meeting_id": {"$in": meeting_ids}}))
            region_stats = list(db.primary.aggregate([
                {
                    "$group": {
                        "_id": "$region",
                        "count": {"$sum": 1}
                    }
                }
            ]))

            if region:
                account_stats = list(db.primary.aggregate([
                    {"$match": {"region": region}},
                    {"$group": {
                            "_id": "$account",
                            "count": {"$sum": 1}
                        }
                    }
                ]))

            result["pri_ins"] = pri_ins
            result["region_stats"] = region_stats
            result["account_stats"] = account_stats
            print(result["account_stats"])

            logger.info(f"Returning {len(pri_ins)} insights")

        except Exception as e:
            logger.critical(f"Failed to filter incidents: {str(e)}", exc_info=True)

        return result
