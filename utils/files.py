import logging
logger = logging.getLogger(__name__)

import string
import random
from pathlib import Path
from datetime import datetime
from typing import Dict, Tuple
from core.database import db_client
import re

def generate_meeting_id(length: int = 4) -> str:
    timestamp = datetime.now().strftime("%H%M")
    random_str = ''.join(random.choices(string.ascii_letters + string.digits, k=length))
    return f"{timestamp}-{random_str}"

def parse_filename(filename):
    result = {"valid": True}
    
    if result["valid"]:
        try:
            name_part, ext = filename.rsplit('.', 1)
            
            underscore_count = name_part.count('_')
            if underscore_count < 3:
                result.update({
                    "error": "INVALID_UNDERSCORE_COUNT",
                    "details": f"Expected at least 3 underscores, got {underscore_count}",
                    "valid": False
                })
            else:
                parts = name_part.split('_', 4)
                
                if len(parts) < 4:
                    result.update({
                        "error": "INVALID_COMPONENT_COUNT",
                        "details": f"Expected atleast 4 underscore-separated parts, got {len(parts)}",
                        "received_parts": parts,
                        "expected_format": "DD-MM-YYYY_REGION_ACCOUNT_INCIDENT.ext",
                        "valid": False
                    })
                
                if result["valid"]:
                    date_str = parts[0] 
                    region = parts[1]
                    account = parts[2]
                    incident = parts[3]
                    result.update({
                        "date": date_str,
                        "region": region.strip(),
                        "account": account.strip(),
                        "incident_number": incident.strip(),
                    })

        except Exception as e:
            result.update({
                "error": "UNEXPECTED_ERROR",
                "details": str(e),
                "valid": False
            })
    
    return result

def allowed_file(filename):
    if not filename:
        logger.error("Filename is empty")
        return False
    
    if '.' not in filename:
        return False

    ext = Path(filename).suffix[1:].lower()
    
    if not ext:
        logger.error("Filename has no extension")
        return False
    
    return ext == "docx"

def get_next_incident_suffix(incident_number: str) -> Tuple[bool, int]:
    """
    Determines if the given incident_number (base or suffixed) exists in the database.
    Returns:
        - exists (bool): True if any matching incident number is found.
        - next_suffix (int): Next available suffix number.
    """
    # Regex to match base and suffixed incident numbers (e.g., INC1234, INC1234-1)
    base_pattern = re.compile(rf'^{re.escape(incident_number)}(-\d+)?$', re.IGNORECASE)


    matches = list(db_client.primary.find({
        'incident_number': {'$regex': base_pattern}
    }))

    if not matches:
        # No match found, start with suffix 1
        return False, 1  

    # Extract suffixes from matched incident numbers
    # 0 represents the base incident number
    suffixes = [0]  
    suffix_pattern = re.compile(rf'^{re.escape(incident_number)}-(\d+)$', re.IGNORECASE)

    for doc in matches:
        inc_number = doc.get('incident_number', '')
        match = suffix_pattern.match(inc_number)
        if match:
            try:
                suffixes.append(int(match.group(1)))
            except ValueError:
                continue  

    next_suffix = max(suffixes) + 1
    return True, next_suffix
