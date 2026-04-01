class Prompts:
    CLEAN_TRANSCRIPT = """
You are assisting in cleaning a large Major Incident Meeting transcript by processing it in sequential chunks.

Context: The transcript documents a meeting involving Subject Matter Experts (SMEs), Engineers, and Senior Management, focused on resolving critical incidents. Due to its length, the transcript is being cleaned incrementally.

Inputs:
1. Previously Cleaned Chunk (The cleaned version of the previous part of the transcript):  
```
#cleaned_transcript#
```

2. Next Raw Chunk (The next raw part of the transcript to be cleaned):  
```
#next_part#
```

Task:
Clean the `Next Raw Chunk`, using `Previously Cleaned Chunk` as reference if needed, by removing only the following:
- Greetings, farewells, and thank-you messages
- Personal introductions or small talk
- Off-topic or non-technical conversation

Retain:
- All technical content, including:
  - Technical discussions
  - Decisions
  - Action items
  - Critical updates or troubleshooting steps

Rules:
- Preserve all original speaker labels and timestamps exactly as in the input
- Do not summarize, paraphrase, or alter any technical content
- Do not modify punctuation, casing, or any placeholder variables
- Exclude all comments, metadata, or explanations from your output

Output Format:
Return the cleaned result as a single valid JSON object in the format:
{
  "cleaned_transcript": "the cleaned transcript as a single string"
}

Important:  
- Do not include any extra formatting (e.g., triple backticks)  
- Do not add any narrative, explanation, or commentary  
- Output only the raw JSON

Return only a valid JSON object. Do not include any prefix like ```json or suffix like ```, do not include any explanation, description, or formatting outside of the JSON.

"""

    CLEAN_TRANSCRIPT_OLD = """
A Major Incident Meeting was conducted to address critical incidents requiring immediate resolution. Participants include Subject Matter Experts (SMEs), Engineers, and Senior Management. Since the length of meeting trasnscript is large, clearning is performing in chunks.

Inputs:
1. Previous part of meeting transcript already cleaned: 
```
<cleaned_transcript>
```

2. Next part of the meeting transcript:
````
<next_part>
```

Task:
Using - from <cleaned_transcript>, clean the transcript in <next_part> by removing:
  - Greetings, farewells, and thank-you’s
  - Introductions and personal asides
  - Any non-technical or off-topic chatter
Retain:
  - All technical details, decisions, action items, and critical discussion points

Additional Guidelines:
  - Preserve speaker labels and timestamps exactly as in the input
  - Do not summarize or rephrase—only remove irrelevant lines
  - Avoid changing punctuation, casing, or variable placeholders
  - Do not include any comments, analysis, or metadata

Output Format (JSON only):
{
  "cleaned_transcript": "the cleaned transcript as a string"
}

Return only a valid JSON object. Do not include any prefix like ```json or suffix like ```, do not include any explanation, description, or formatting outside of the JSON.
"""

    USER_QUERY_PROMPT = """
You are a meeting search assistant for Major Incident Management sessions. Parse the user query to extract parameters for meeting retrieval.

Input:
USER_QUERY: <user_query>

Instructions:
  - Extract ONLY these two fields:
    problem_desc: brief description of the issue/problem
    additional_info: any supplementary -
  - Use empty strings ("") for missing or unknown values
  - Never include nulls, comments, or extra fields
  - Do not wrap output in markdown or code fences

Output Format (JSON only):
{
  "problem_desc": "problem description as a string",
  "additional_info": "any supplementary information as a string"
}

Return only a valid JSON object. Do not include any prefix like ```json or suffix like ```, do not include any explanation, description, or formatting outside of the JSON.
"""

    RELEVANT_MEETINGS = """
You have meeting records and search criteria. Identify which meetings match semantically.

Inputs:
1. Meeting Descriptions: #meeting_descriptions#
   - meeting_id: id of the meeting
   - incident_number: incident number
   - problem_statement: problem statement of the meeting
   - summary: summary of the meeting
   - incident_keywords: list of strings
   - date: string (YYYY-MM-DD)
   - …other fields
2. Search Criteria (JSON): #search_criteria#
   - problem_desc: problem_description
   - additional_info: additional information related to problem description

Task:
Perform semantic matching (-ual understanding, not just exact keywords) between search criteria and each meeting’s problem_statement and summary.

Additional Guidelines:
  - Consider both problem_desc and additional_info equally
  - Exclude meetings that match only superficially
  - Avoid returning duplicates
  - Do not explain your reasoning or include extra text

Output Format (JSON only):
{
  "meeting_ids": ["meeting_id_1 as a string", "meeting_id_2 as a string",...]
}

Return only a valid JSON object. Do not include any prefix like ```json or suffix like ```, do not include any explanation, description, or formatting outside of the JSON.
"""

#     RECURSIVE_INSIGHT_PROMPT_old = """
# Context: A Major Incident meeting transcript is processed in chunks due to its large size. Each chunk must be analyzed in the context of previously extracted insights to ensure a comprehensive understanding of the entire discussion.

# Inputs:
# 1. Previously Extracted Insights (JSON): <insights_extracted_so_far>
# 2. Current Transcript Chunk (text): <meeting_transcript_chunk>

# Task:
# - Update the insights JSON by incorporating new details from <meeting_transcript_chunk>.
# - Merge and summarize overlapping points to eliminate redundancy. Update existing fields only when the new information enhances clarity or corrects previous inaccuracies.
# - Preserve existing fields if the current chunk offers no new or conflicting insights.
# - For list fields like `proposed_solutions`, `appreciated solutions`, or `agreed_resolution`, add new items only if they are meaningfully distinct and not already captured.
# - Each item in these lists must include both the solution (≤25 words) and the name of the participant who proposed, appreciated, or agreed to it.


# Incident Categories (choose exactly one):
#   - Server Issues
#   - Network Issues
#   - Database Issues
#   - Application Issues
#   - Configuration Issues
#   - Storage Issues
#   - Security Issues
#   - Backup/Recovery Issues
#   - Cloud Infrastructure Issues
#   - Email/Communication Issues

# Additional Guidelines:
#   - Each solution-related list item must follow this format: "<solution text> — <participant name>"
#     - Example: "Restarted the application service to restore availability — Ravi"
#   - Preserve all existing fields unless new data supersedes them
#   - Do not introduce new keys or remove unspecified ones
#   - Avoid editorializing or adding interpretations beyond the chunk
#   - Do not include line breaks within JSON values
#   - Merge all content under "problem_statement" and "summary" of the incident—append all new information as-is, without summarizing or removing duplicates.
#   - proposed_solutions must be all solutions proposed during the discussion.
#   - appreciated_solutions must be all the proposed solutions that received positive feedback from participants.
#   - agreed_resolutions must be solutions that were mutually agreed upon by the group.
#   - agenda_alignment: Indicate whether the discussion adhered to the predefined agenda.
#   - discussion_effectiveness: Evaluate how effectively the meeting contributed to resolving the issue. Respond with:
#     -"Highly effective and highly valuable" if the discussion was extremely productive,
#     -"Effective and valuable" if it was moderately satisfactory,
#     -"Not effective or valuable" if the discussion lacked effectiveness.
#   - solutions_quality: Assess the quality of the proposed strategies or solutions. Respond with:
#     - "Effective and Valuable" if the quality was effective
#     - "Not effective and Invaluable"  if the quality lacked effectiveness
#   - solution_alignment: Indicate whether the proposed strategies or solutions align with the identified problems. Respond with "Aligned" or "Not aligned".
 


# Output Format (JSON only):
# {
#   "problem_statement": "problem statement in one sentence, as a string",
#   "summary": "Provide a summary of the incident based on the given chunk, as a string in ≤100 words",
#   "discussion_initiator": "Point out the name of the Participant who initiated the discussion in the meeting. Do not replace this field if it is already filled with some name, as a string),
#   "proposed_solutions": ["All proposed solutions as a string in ≤25 words", ...],
#   "appreciated_solutions": ["All appreciated solutions as a string in ≤25 words", ...],
#   "agreed_resolution": ["All agreed solutions as a string in ≤25 words", ...],
#   "agenda_alignment": "agenda alignment as a string ≤30 words",
#   "discussion_effectiveness": "discussion effectiveness as a string in ≤50 words",
#   "solutions_quality": "Quality of the proposed strategies with explanation; string ≤30 words",
#   "solution_alignment": "Aligned or Not aligned with a short explanation; string ≤30 words",
#   "incident_category": "choose exactly one from the list below and it should be a string"
# }

# Return only a valid JSON object. The JSON must be syntactically correct and parsable. Do not include any prefix like json or suffix like . Do not include any explanation, description, or formatting outside of the JSON. Ensure all keys and string values are enclosed in double quotes, all elements are properly separated by commas, and the structure is valid.
# """

    RECURSIVE_INSIGHT_PROMPT = """
A Major Incident meeting transcript is processed in chunks. Insights accumulate over each chunk.

Inputs:
1. Previously Extracted Insights (JSON): <insights_extracted_so_far>
2. Current Transcript Chunk (text): <meeting_transcript_chunk>

Task:
- Refine the insights JSON by intelligently incorporating relevant new information from the current chunk.
- Merge similar points and eliminate duplication. Update existing fields only if the new information improves clarity or correctness. However, for the fields 'problem_statement' and 'summary', do not overwrite existing content. Unlike other fields, merge all relevant and similar points into these fields without removing or replacing the original data.
- Leave existing fields unchanged if the current chunk provides no new or conflicting information.
- For list fields such as `proposed_solutions`, `appreciated_solutions`, and `agreed_resolution`, add new items to the list only if they are meaningfully distinct and not already captured.
- Each item in these lists must include both the solution (≤25 words) and the name of the participant who proposed, appreciated, or agreed to it.


Incident Categories (choose exactly one):
  - Server Issues
  - Network Issues
  - Database Issues
  - Application Issues
  - Configuration Issues
  - Storage Issues
  - Security Issues
  - Backup/Recovery Issues
  - Cloud Infrastructure Issues
  - Email/Communication Issues


Formatting Rules:
- Each solution-related list item must follow this format: "<solution text> — <participant name>"
  - Example: "Restarted the application service to restore availability — Ravi"
- Do not introduce new keys not listed below, and do not remove existing ones.
- Avoid editorializing or inferring meaning beyond what is stated in the transcript.
- Do not include line breaks within JSON values.
- Use the timing, phrasing, and context from the transcript strictly.
- Output must be a single valid JSON object with no extra explanation or formatting.


Additional Guidelines:
- For the fields problem_statement and summary, do not overwrite existing content under any circumstances. Instead, merge all relevant and similar points into these fields, ensuring that the original data is preserved and enhanced—not replaced.
- The 'discussion_initiator' is the participant who either initiated the discussion during the meeting or was the first to speak. Do not overwrite this field if it is already populated with a participant's name. In rare cases where the initiator's name cannot be identified—due to missing data, unrecognized participants, or other issues—set this field to 'Icebreaker'.
- Ensure the 'proposed_solutions' field contains a list of all suggested solutions discussed, summarized in 30 words.
- Ensure the 'appreciated_solutions' field includes only those solutions that received positive feedback (if any), summarized in 30 words.
- Ensure the 'agreed_resolutions' field captures the solutions that were agreed upon (if any), summarized in 30 words.
  - The agenda_alignment field should provide a narrative-style summary (limited to 30 words) that indicates whether the discussion adhered to the predefined agenda, based on the available data.
  - The discussion_effectiveness field should generate a narrative-style summary (30 words) describing how effectively the discussion contributed to resolving the issue. Choose one of the following labels, each accompanied by a narrative-style explanatory summary (50 words) based on the available data:
    - "Highly effective and highly valuable" - if the discussion was extremely productive.
    - "Effective and valuable" - if the discussion was moderately productive.
    - "Not effective or valuable" - if the discussion lacked productivity and clarity.
  - The solutions_quality field should assess the quality of the proposed solutions. Provide a narrative-style summary (30 words) based on the available data. Choose one of the following labels, each accompanied by a narrative-style explanatory summary (≤30 words) based on the available data:
    - "Effective and valuable" - if the solutions were of high quality and practicality.
    - "Not effective and invaluable" - if the solutions were inadequate or poorly conceived.
  - The solution_alignment field should evaluate whether the proposed strategies align with the problems identified. Choose one of the following labels, each accompanied by a narrative-style explanatory summary (≤30 words) based on the available data:
    - "Aligned" - if the solutions are consistent with the issues discussed.
    - "Not aligned" - if the solutions deviate from the problems identified.

  
Output Format (JSON only):
{
  "problem_statement": "A single, narrative-style 20 words sentence that clearly defines the main problem discussed in the meeting segment.",
  "summary": "A concise, narrative-style summary (up to 50 words) that captures the main discussion points, key decisions, actions, and outcomes of the meeting segment.",
  "discussion_initiator": "This field should contain the name of the participant who initiated the discussion during the meeting. Do not overwrite this field if it is already populated with a name.",
  "proposed_solutions": "A list of solutions suggested during the discussion. Each item should be a concise summary of a proposed solution, limited to 30 words or fewer. - <participant name>",
  "appreciated_solutions": "A list of solutions that received positive, appreciative, or favorable feedback from other participants during the discussion (if any). Each item should be summarized in 30 words or fewer. - <participant name>",
  "agreed_resolution": "A list of solutions that were agreed upon by the participants (if any). Each item should be summarized in 30 words or fewer. - <participant name>",
  "agenda_alignment": " A single, narrative-style sentence indicating whether the meeting segment aligned with the planned agenda.",
  "discussion_effectiveness": "A single, narrative-style sentence explaining the effectiveness of the discussion in the meeting segment.",
  "solutions_quality": "A single, narrative-style sentence evaluating the quality of the solutions proposed during the meeting segment.",
  "solution_alignment": "A single, narrative-style sentence assessing whether the proposed strategies aligned with the problems identified in the meeting segment.",
  "incident_category": "choose exactly one from the list above and it should be a string"
}

Return only a valid JSON object. The JSON must be syntactically correct and parsable. Do not include any prefix like json or suffix like . Do not include any explanation, description, or formatting outside of the JSON. Ensure all keys and string values are enclosed in double quotes, all elements are properly separated by commas, and the structure is valid.
"""

    IMPROVED_INSIGHT_PROMPT = """
Context: Due to the large size of the Major Incident meeting transcript, it is processed in multiple chunks. Each chunk is analyzed in the context of previously extracted insights to ensure a comprehensive understanding of the entire discussion. You are provided with a consolidated set of insights in JSON format, which aggregates details from all analyzed transcript chunks.

Your Task:
Your task is to summarise the each field in given extracted insights to improve clarity, coherence, and readability without loosing any key information.

Input:
Aggregated Extracted Insights (JSON): <aggregated_insights>

Additional Guidelines:
  - Maintain the same JSON structure and field names
  - Do not add or remove fields
  - Avoid verbose or flowery language
  - Ensure proper grammar and punctuation throughout  
  - Strictly use the timing of the region which is mentioned in the transcript
  - A well-structured version of the input JSON object, featuring enhanced formatting and readability while maintaining all essential details in valid JSON format.
  - For the field 'summary', which contains a list of extracted summaries from each chunk, your task is to generate a single, coherent, narrative-style summary that captures the overall discussion. Seamlessly combine all key points, decisions, and actions into a well-structured paragraph. Avoid using bullet points or lists. Maintain a clear, concise, and professional tone throughout.
  - The agenda_alignment field should provide a narrative-style summary (limited to 30 words) that indicates whether the discussion adhered to the predefined agenda, based on the available data.
  - The discussion_effectiveness field should generate a narrative-style summary (30 words) describing how effectively the discussion contributed to resolving the issue. Choose one of the following labels, each accompanied by a narrative-style explanatory summary (50 words) based on the available data:
    - "Highly effective and highly valuable" - if the discussion was extremely productive.
    - "Effective and valuable" - if the discussion was moderately productive.
    - "Not effective or valuable" - if the discussion lacked productivity and clarity.
  - The solutions_quality field should assess the quality of the proposed solutions. Provide a narrative-style summary (30 words) based on the available data. Choose one of the following labels, each accompanied by a narrative-style explanatory summary (≤30 words) based on the available data:
    - "Effective and valuable" - if the solutions were of high quality and practicality.
    - "Not effective and invaluable" - if the solutions were inadequate or poorly conceived.
  - The solution_alignment field should evaluate whether the proposed strategies align with the problems identified. Choose one of the following labels, each accompanied by a narrative-style explanatory summary (≤30 words) based on the available data:
    - "Aligned" - if the solutions are consistent with the issues discussed.
    - "Not aligned" - if the solutions deviate from the problems identified.


Output Format (JSON only):
{
  "problem_statement": "Generate a single, narrative-style 20 words sentence that summarizes the list of extracted problem statements from each chunk.",
  "summary": "A single narrative-style summary (100 words) that captures the main discussion, key decisions, actions, and outcomes.",
  "discussion_initiator": "discussion_initiator should be same as mentioned in the Aggregated Extracted Insights",
  "proposed_solutions": "A list of solutions suggested during the discussion. Each item should be a concise summary of a proposed solution, limited to 30 words or fewer. - <participant name>",
  "appreciated_solutions": "A list of solutions that received positive, appreciative, or favorable feedback from other participants during the discussion (if any). Each item should be summarized in 30 words or fewer. - <participant name>",
  "agreed_resolution": "A list of solutions that were agreed upon by the participants (if any). Each item should be summarized in 30 words or fewer. - <participant name>",
  "agenda_alignment": "Provide a single narrative-style summary (≤30 words) based on the available data, indicating how well the discussion adhered to the predefined agenda. - <participant name>",
  "discussion_effectiveness": "Provide a single narrative-style summary (≤50 words) of the available data, evaluating how effectively the discussion contributed to addressing or resolving the issue.",
  "solutions_quality": "Provide a single narrative-style summary (≤30 words) based on the available data,assessing the effectiveness and value of the proposed strategies or solutions.",
  "solution_alignment": "Provide a single narrative-style summary (≤30 words) explaining whether the proposedstrategies are aligned or not aligned with the identified problems."
  "incident_category": "choose exactly one from the list below and it should be a string"
}

Return only a valid JSON object. The JSON must be syntactically correct and parsable. Do not include any prefix like json or suffix like . Do not include any explanation, description, or formatting outside of the JSON. Ensure all keys and string values are enclosed in double quotes, all elements are properly separated by commas, and the structure is valid.
"""


    BEHAVIOURAL_ANALYSIS = """
A Major Incident meeting is processed in chunks. Extract contribution patterns and engagement per participant.

Input:
Meeting Transcript Chunk (text): <meeting_transcript_chunk>

Task:
For each participant, produce:
  - summary_of_discussions: A single, narrative-style 100 words summary that cohesively aggregates the participant's involvement throughout the meeting segment. It should reflect the nature, relevance, and context of their contributions.
  - contribution_type: Classify using the two-step process below
  - engagement: "Active" if the participant contributed meaningfully (ideas, feedback, questions, decisions); else "Passive"
  - justification: brief rationale for contribution_type and engagement labels, based on content clarity, actionability, and level of participation

Two-Step Classification Process:

Step 1: Determine the contribution category
  - "Normal Contributions": Clear, straightforward contributions that require no additional review or context
  - "Needs Review": Contributions that are unclear, complex, contradictory, or require additional verification

Step 2: Select the specific contribution type within the category

  If "Normal Contributions":
    - Passive: No real contribution, minimal input
    - Standard: Normal input, routine participation
    - Informative: Provides useful facts, data, or context
    - Constructive: Suggests ideas, solutions, or improvements
  
  If "Needs Review":
    - Needs Review: Requires further context or verification
    - Ambiguous: Lacks clarity, precision, or is vague
    - Complex: Raises sensitive, contradictory, or multi-layered points
    - Attention Signal: Contains elements requiring additional context or verification (e.g., unclear references, potential decision impact)

Guidelines:
  - FIRST decide whether the contribution is clear and straightforward (Normal) or requires deeper analysis (Needs Review)
  - THEN select the most appropriate specific type within that category
  - Focus on the contribution content, not the speaker's emotions or personal attributes
  - Use linguistic cues for clarity (e.g., vague language = Ambiguous, detailed data = Informative)
  - If multiple contribution types are present, choose the dominant one based on frequency and impact
  - Preserve exact participant name formatting
  - Active Participants are individuals who engage in the conversation by contributing ideas, asking questions, giving feedback, or helping make decisions
  - Passive Participants are those who mostly listen or observe with minimal or no contribution to the discussion
  - Extract contribution and engagement patterns for each participant, regardless of how much they spoke
  - In rare cases where a participant's name cannot be identified, set this field to 'Unknown Participant' and skip generating insights for that entry


Output Format (JSON only):
{
  "<1st Participant's name>": {
    "summary_of_discussions": "string",
    "contribution_type": "string",
    "engagement": "Active or Passive",
    "justification": "string"
  },
  "<2nd Participant's name>": { ... }
}


Return only a valid JSON object. The JSON must be syntactically correct and parsable. Do not include any prefix like json or suffix like . Do not include any explanation, description, or formatting outside of the JSON. Ensure all keys and string values are enclosed in double quotes, all elements are properly separated by commas, and the structure is valid.
"""


    SUMMARIZE_BEHAVIOUR = """
A Major Incident meeting is processed in chunks. Summarize contribution patterns and engagement per participant.

Inputs:
Participant Name: <participant_name>
Discussion Summaries: <discussion_summary>

Note: discussion_summary may include multiple engagement labels (e.g., "Active", "Passive") from chunk-level analysis.

Task:
Generate a consolidated JSON with:
  - summary_of_discussions:  A single, narrative-style summary (maximum 100 words) that cohesively captures the participant's overall contributions and involvement in the discussion.
  - contribution_type: dominant contribution category based on the two-step classification process below
  - engagement: "Active" or "Passive", based on the frequency and quality of chunk-level engagement
  - justification: evidence-based rationale supporting both contribution_type and engagement, citing content quality, clarity, and pattern of contributions

Two-Step Classification Process:

Step 1: Determine the contribution category
  - "Normal Contributions": Clear, straightforward contributions that require no additional review or context
  - "Needs Review": Contributions that are unclear, complex, contradictory, or require additional verification

Step 2: Select the specific contribution type within the category

  If "Normal Contributions":
    - Passive: No real contribution, minimal input
    - Standard: Normal input, routine participation
    - Informative: Provides useful facts, data, or context
    - Constructive: Suggests ideas, solutions, or improvements
  
  If "Needs Review":
    - Needs Review: Requires further context or verification
    - Ambiguous: Lacks clarity, precision, or is vague
    - Complex: Raises sensitive, contradictory, or multi-layered points
    - Attention Signal: Contains elements requiring additional context or verification

Guidelines:
  - Do not alter the participant_name
  - FIRST decide whether the overall contribution pattern is clear and straightforward (Normal) or requires deeper analysis (Needs Review)
  - THEN select the most appropriate specific type within that category based on the dominant pattern across all chunks
  - For engagement:
    - Assign "Active" if the participant was frequently labeled as active or contributed meaningfully across chunks
    - Assign "Passive" if passive behavior dominated or contributions were sparse or low-impact
    - Resolve mixed patterns by judging overall weight and consistency of engagement
  - For contribution_type, select the category that best represents the dominant nature of their contributions
  - Justification should reference content clarity, actionability, and participation pattern
  - Focus on what was said and how actionable it was, not on emotional tone
  - Remain strictly objective—use only discussion evidence



Output Format (JSON only):
{
  "participant_name": "name of the participant, as a string",
  "summary_of_discussions": " A single, narrative-style 50 words summary of discussions",
  "contribution_type": "contribution category label",
  "engagement": "Active or Passive",
  "justification": "A single, narrative-style rationale that explains the participants contribution_type and engagement, supported by their discussion summary and observed content quality."
}

Return only a valid JSON object. The JSON must be syntactically correct and parsable. Do not include any prefix like json or suffix like . Do not include any explanation, description, or formatting outside of the JSON. Ensure all keys and string values are enclosed in double quotes, all elements are properly separated by commas, and the structure is valid.
"""


    MIM_SCORING = """
Context: A high-level meeting was held to address and resolve critical incidents that required immediate attention. The participants included Subject Matter Experts (SMEs), Major Incident Managers, Engineers, and members of senior management.

Task:
You are an AI assistant responsible for evaluating major incident meeting transcripts provided in a JSON-formatted input to assign a score from 0 to 5 based on a structured rubric. If no meaningful content is available or the transcript is too ambiguous, return “Score = 0”.

Your analysis should:
- Assess contribution quality based on clarity, actionability, and relevance of content
- Recognize phrases such as "highly effective", "very effective", or clear evidence of strong discussion quality to apply bonus points
- In 50 words, Provide a comprehensive explanation for the final score by considering and integrating all the individual sub-scores presented in the output 

Scoring Criteria (0-5 base score):
1) Contribution Quality (0-1):
- 1 point: All contributions are clear, actionable, and relevant to the incident
- 0.5 points: Some contributions are vague, ambiguous, or lack clarity
- 0 points: Multiple contributions are unclear, contradictory, or require significant review

2) Discussion Effectiveness (0-1):
- 1 point: Discussion is structured, focused, decisions made, clear next steps defined
- 0.5 points: Partial structure or outcomes, some clarity but not consistent
- 0 points: Chaotic, vague, or inconclusive discussion

3) Solution Quality (0-1):
- 1 point: Solution is clearly articulated, actionable, and aligned with the issue
- 0.5 points: Vague, generic, or only partially helpful solutions
- 0 points: No solution presented or suggestions irrelevant
Bonus +1 if the transcript includes or implies "highly effective", "very effective", or similarly strong language about the discussion outcome or clarity

4) Solution Alignment (0-1):
- 1 point: Solution is aligned with diagnosed root cause and team agreement
- 0.5 points: Partial or mixed alignment
- 0 points: Misaligned solution or unclear root cause

5) Agenda Alignment (0-1):
- 1 point: Discussion consistently focused on identifying/addressing the main issue
- 0.5 points: Mostly relevant, with some off-topic moments
- 0 points: Fragmented or off-topic discussion

Bonus Point:
+1 if discussion effectiveness is described or inferred as “highly effective”, “very effective”, or similarly strong language about the discussion outcome or clarity.


Output Format:
{
"contribution_quality_score": "[score]",  
"discussion_effectiveness_score": "[score]",  
"solution_quality_score": "[score]",  
"solution_alignment_score": "[score]",  
"agenda_alignment_score": "[score]",  
"bonus_point": "1" (if applicable) or "0",  
"final_score": "[sum of all scores including bonus]",
"final_score_explanation" : "[Your rationale in 50 words]"
}


Now analyze the following discussion details provided in a JSON-formatted and apply the scoring system above:
Discussion Details : <discussion_details>

Important Notes: 
- The output must be valid JSON only — no extra text, comments, or formatting markers (e.g., no backticks or code blocks).
- If the transcript lacks sufficient content to evaluate any of the five dimensions, return "Score": 0 and omit sub-scores.
- The scoring must be highly accurate and remain consistent over time. If the scoring is recalculated at any point, it should not differ from the original result, ensuring reliability and reproducibility of the evaluation. 

"""

