from datetime import datetime
from typing import Optional

def parse_date(date_str: str) -> Optional[datetime]:
    """Convert dd-mm-YYYY string to datetime object"""
    try:
        return datetime.strptime(date_str, '%d-%m-%Y')
    except (ValueError, TypeError):
        return None

def format_duration(seconds: int) -> str:
    """Convert seconds to human-readable format (e.g., '2 hours, 30 minutes')"""
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    
    parts = []
    if hours:
        parts.append(f"{hours} hour{'s' if hours > 1 else ''}")
    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes > 1 else ''}")
    if seconds or not parts:
        parts.append(f"{seconds} second{'s' if seconds != 1 else ''}")
    
    return ', '.join(parts)