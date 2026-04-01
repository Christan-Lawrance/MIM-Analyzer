import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from pathlib import Path
import sys
import os
from config import Config

_logging_configured = False

def configure_logging():
    global _logging_configured
    if _logging_configured:
        return

    try:
        mim_logger = logging.getLogger()
        for handler in mim_logger.handlers[:]:
            mim_logger.removeHandler(handler)

        logs_dir = Config.BASE_DIR.joinpath("logs")
        logs_dir.mkdir(parents=True, exist_ok=True)
        
        log_file = os.path.join(logs_dir, f"mim_analyzer_{datetime.now().strftime('%Y%m%d')}.log")

        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setFormatter(formatter)
        

        mim_logger.setLevel(logging.DEBUG if Config.DEBUG.lower() == "true" else logging.INFO)
        mim_logger.addHandler(file_handler)

        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler.setLevel(logging.DEBUG)
        mim_logger.addHandler(console_handler)

        
        _logging_configured = True
        logging.info("Logging system initialized")
        logging.debug("Logging Debug Test")
        
    except Exception as e:
        sys.stderr.write(f"CRITICAL: Failed to configure logging: {str(e)}\n")
        sys.exit(1)