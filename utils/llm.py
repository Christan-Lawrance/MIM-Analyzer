import logging
logger = logging.getLogger(__name__)

from config import Config
from openai import AzureOpenAI, BadRequestError
 

import os
import pathlib
from datetime import datetime
class Logger:
    @classmethod
    def write(cls, msg, log_type=""):
        dt = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        formatted_msg = f"{log_type} {dt} {msg}"
        try:
            # write as UTF-8 bytes to avoid Windows cp1252 encode errors
            sys.stdout.buffer.write((formatted_msg + "\n").encode("utf-8", errors="replace"))
            sys.stdout.buffer.flush()
        except Exception:
            # fallback to print if buffer isn't available
            print(formatted_msg)

    @classmethod
    def error(cls, msg):
        cls.write(msg=msg, log_type="ERROR")

    @classmethod
    def debug(cls, msg):
        cls.write(msg=msg, log_type="DEBUG")
 

class LLM(object):

    def execute(prompt):
        count = len(prompt.split(" "))
        Logger.debug("PROMPT-START")
        Logger.debug(f"No of input Tokens:{count}")
        response = ""
        try:
            client = AzureOpenAI(
                azure_endpoint = Config.AZURE_OPENAI_ENDPOINT,
                api_key = Config.AZURE_OPENAI_API_KEY,
                api_version = Config.AZURE_OPENAI_VERSION
            )
            llm_response = client.chat.completions.create(
                model = "gpt-4o",
                messages = [
                    {"role" : "user", "content" : prompt}
                ]
            )

            response = llm_response.choices[0].message.content

    
            # Fix to avoid JSON parsing failures
            if("```" in response):
                response = response.replace("```json","").replace("```","")
        except BadRequestError as e:
            # Handle Azure content filter errors specifically
            if 'content_filter' in str(e):
                logger.warning(f"Content filter triggered for prompt (returning empty): {e.code}")
                logger.debug(f"Content filter details: {e}")
            else:
                logger.error(f"Azure OpenAI BadRequest Error: %s", str(e))
            return ""
        except Exception as e:
            logger.error("LLM Response Error: %s", str(e))
            return ""
        
        count = len(response.split(" "))
        Logger.debug(f"No of output Tokens:{count}")
        return response