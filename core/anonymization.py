import logging
import re
from datetime import datetime, timedelta
from core.database import db_client

logger = logging.getLogger(__name__)

class ParticipantAnonymizer:
    """
    Handles batch anonymization of participant names in meetings older than 90 days.
    Updates records directly in the database for efficiency.
    Recursively processes all fields including nested objects and arrays.
    """
    
    DAYS_THRESHOLD = 90
    ANONYMIZATION_FLAG = "participants_anonymized"
    
    @staticmethod
    def _extract_name_variants(full_name):
        """
        Generate all possible variations of a participant name for matching.
        Handles formats like "ADSUL, AVINASH", "Avinash Adsul", etc.
        
        Args:
            full_name: Full participant name (e.g., "ADSUL, AVINASH" or "Muhammad Ali Raza")
            
        Returns:
            set: Set of all possible name variations
        """
        if not full_name or not isinstance(full_name, str):
            return set()
        
        variants = set()
        variants.add(full_name)  # Add original
        
        # Handle "LASTNAME, FIRSTNAME" format
        if ',' in full_name:
            parts = [p.strip() for p in full_name.split(',')]
            # Add components individually
            for part in parts:
                variants.add(part)
            # Add reversed format
            reversed_name = ' '.join(reversed(parts))
            variants.add(reversed_name)
        
        # Split by space and handle multi-word names
        name_parts = full_name.split()
        if len(name_parts) > 1:
            # Add each word individually
            for part in name_parts:
                variants.add(part)
            # Add all permutations for flexibility
            for i in range(len(name_parts)):
                for j in range(i+1, len(name_parts)+1):
                    variants.add(' '.join(name_parts[i:j]))
        
        # Add case variations (lowercase, uppercase, title case)
        new_variants = set()
        for variant in variants:
            new_variants.add(variant.lower())
            new_variants.add(variant.upper())
            new_variants.add(variant.title())
        
        variants.update(new_variants)
        return variants
    
    @staticmethod
    def _build_name_mapping(meeting):
        """
        Build a deterministic mapping of participant names to anonymized versions.
        Maps from the 'participants' array which contains the actual full names.
        Handles multiple name format variations.
        
        Args:
            meeting: Database record
            
        Returns:
            dict: Mapping of {original_name_variant: "Participant X"}
        """
        name_mapping = {}
        
        # Use the participants array as the definitive source of participant names
        if "participants" in meeting and isinstance(meeting.get("participants"), list):
            participants = meeting["participants"]
            for idx, full_name in enumerate(participants, 1):
                if isinstance(full_name, str) and full_name.strip():
                    # Generate all variants of this name
                    variants = ParticipantAnonymizer._extract_name_variants(full_name)
                    anonymized = f"Participant {idx}"
                    
                    # Map all variants to the same participant number
                    for variant in variants:
                        if variant:  # Skip empty strings
                            name_mapping[variant] = anonymized
        
        return name_mapping
    
    @staticmethod
    def _replace_names_recursive(obj, name_mapping):
        """
        Recursively traverse and replace participant names in all string fields.
        Handles nested dicts, lists, and other types.
        Uses case-insensitive matching for name variants.
        
        Args:
            obj: Object to process (str, dict, list, or other)
            name_mapping: Dict mapping original names (any case) to "Participant X"
            
        Returns:
            Processed object with names replaced
        """
        if isinstance(obj, str):
            # Replace names using word boundaries
            result = obj
            # Sort by length (longest first) to avoid partial replacements
            for original_name in sorted(name_mapping.keys(), key=len, reverse=True):
                anon_name = name_mapping[original_name]
                # Use word boundary regex with case-insensitive matching
                # This catches "AVINASH", "Avinash", "avinash" all as the same
                pattern = r'\b' + re.escape(original_name) + r'\b'
                result = re.sub(pattern, anon_name, result, flags=re.IGNORECASE)
            
            # Remove consecutive duplicate participant references (e.g., "Participant 2 Participant 2" -> "Participant 2")
            result = re.sub(r'\b(Participant \d+)(\s+\1)+\b', r'\1', result)
            
            return result
        
        elif isinstance(obj, dict):
            # Recursively process dictionary
            return {k: ParticipantAnonymizer._replace_names_recursive(v, name_mapping) for k, v in obj.items()}
        
        elif isinstance(obj, list):
            # Recursively process list
            return [ParticipantAnonymizer._replace_names_recursive(item, name_mapping) for item in obj]
        
        else:
            # Return other types unchanged (int, float, bool, None, etc.)
            return obj
    
    @staticmethod
    def _anonymize_all_fields(meeting, name_mapping):
        """
        Create update dict by recursively replacing names in all fields.
        
        Args:
            meeting: Database record
            name_mapping: Dict mapping names to anonymized versions
            
        Returns:
            dict: Update dictionary with all fields anonymized
        """
        update_dict = {ParticipantAnonymizer.ANONYMIZATION_FLAG: True}
        
        # Process all fields in the meeting
        for key, value in meeting.items():
            if key == "_id":
                # Skip MongoDB ID
                continue
            
            # Recursively replace names in all fields
            anonymized_value = ParticipantAnonymizer._replace_names_recursive(value, name_mapping)
            
            # Only add if it changed
            if anonymized_value != value:
                update_dict[key] = anonymized_value
        
        return update_dict
    
    @staticmethod
    def _anonymize_existing_fields_only(primary_record, secondary_record, name_mapping):
        """
        Create update dict for primary collection.
        Only updates fields that already exist in primary (doesn't add new fields).
        Always includes the anonymization flag.
        
        Args:
            primary_record: Primary collection record
            secondary_record: Secondary collection record (source of anonymization)
            name_mapping: Dict mapping names to anonymized versions
            
        Returns:
            dict: Update dictionary with only existing fields anonymized
        """
        update_dict = {ParticipantAnonymizer.ANONYMIZATION_FLAG: True}
        
        # Get all field names that exist in primary
        primary_fields = set(primary_record.keys()) - {"_id"}
        
        # Process fields from secondary, but only update if they exist in primary
        for key, value in secondary_record.items():
            if key == "_id" or key not in primary_fields:
                # Skip MongoDB ID and fields not in primary
                continue
            
            # Recursively replace names in all fields
            anonymized_value = ParticipantAnonymizer._replace_names_recursive(value, name_mapping)
            
            # Only add if it changed
            if anonymized_value != value:
                update_dict[key] = anonymized_value
        
        return update_dict
    
    @staticmethod
    def _get_processed_date(record):
        """
        Get the processed date from a record.
        Checks both 'processed_timestamp' (secondary) and 'processed_date' (primary).
        
        Args:
            record: Database record
            
        Returns:
            Date string or None
        """
        return record.get("processed_timestamp") or record.get("processed_date")
    
    @staticmethod
    def _parse_date(date_str):
        """
        Parse date string in multiple formats (ISO 8601, DD-MM-YYYY, or datetime objects).
        
        Args:
            date_str: Date string or datetime object
            
        Returns:
            datetime object or None if parsing fails
        """
        try:
            if isinstance(date_str, datetime):
                return date_str
            
            if not isinstance(date_str, str):
                return None
            
            # Handle ISO format like "2025-07-25T13:18:27.081397"
            if 'T' in date_str:
                return datetime.fromisoformat(date_str.split('.')[0])
            
            # Handle DD-MM-YYYY format
            return datetime.strptime(date_str, "%d-%m-%Y")
            
        except Exception as e:
            logger.warning(f"Error parsing date {date_str}: {str(e)}")
            return None
    
    @staticmethod
    def _is_older_than_90_days(upload_date):
        """
        Check if a date is 90+ days old.
        
        Args:
            upload_date: Date string or datetime object
            
        Returns:
            bool: True if older than 90 days, False otherwise
        """
        try:
            parsed_date = ParticipantAnonymizer._parse_date(upload_date)
            if not parsed_date:
                return False
            
            # For ISO format timestamps like "2025-07-25T13:18:27.081397"
            if isinstance(upload_date, str) and 'T' in upload_date:
                try:
                    parsed_date = datetime.fromisoformat(upload_date.split('.')[0])
                except:
                    pass
            
            days_old = (datetime.now() - parsed_date).days
            return days_old >= ParticipantAnonymizer.DAYS_THRESHOLD
        except Exception as e:
            logger.error(f"Error checking date age: {str(e)}")
            return False
    
    @staticmethod
    def anonymize_participants_batch():
        """
        Batch anonymize participants in all meetings older than 90 days.
        Uses comprehensive recursive approach to replace names in all fields.
        Updates both primary_insights and secondary_insights collections.
        
        Returns:
            dict: Statistics about the anonymization process
        """
        stats = {
            "total_processed": 0,
            "primary_updated": 0,
            "secondary_updated": 0,
            "errors": 0
        }
        
        try:
            logger.info("Starting batch participant anonymization with comprehensive field traversal...")
            
            # Query for meetings older than 90 days
            # Note: We process ALL old meetings, including those marked as anonymized
            # to catch cases where anonymization was incomplete
            query = {
                "processed_timestamp": {"$exists": True}
            }
            
            meetings_to_process = list(db_client.secondary.find(query))
            logger.info(f"Found {len(meetings_to_process)} meetings to check for anonymization")
            
            for meeting in meetings_to_process:
                try:
                    # Get processed date from either processed_timestamp or processed_date
                    upload_date = ParticipantAnonymizer._get_processed_date(meeting)
                    meeting_id = meeting.get("meeting_id")
                    
                    if not upload_date:
                        logger.debug(f"Skipping meeting {meeting_id} - no processed date")
                        continue
                    
                    # Check if meeting is old enough
                    if not ParticipantAnonymizer._is_older_than_90_days(upload_date):
                        continue
                    
                    # Check both primary and secondary collections for anonymization flag
                    # Only skip if BOTH are already anonymized
                    primary_record = db_client.primary.find_one({"meeting_id": meeting_id})
                    primary_anonymized = primary_record and primary_record.get(ParticipantAnonymizer.ANONYMIZATION_FLAG) == True
                    secondary_anonymized = meeting.get(ParticipantAnonymizer.ANONYMIZATION_FLAG) == True
                    
                    if primary_anonymized and secondary_anonymized:
                        logger.debug(f"Skipping meeting {meeting_id} - already anonymized in both collections")
                        continue
                    
                    stats["total_processed"] += 1
                    
                    # Build deterministic name mapping from this meeting
                    name_mapping = ParticipantAnonymizer._build_name_mapping(meeting)
                    
                    if not name_mapping:
                        logger.debug(f"No participants found in meeting {meeting_id}")
                        continue
                    
                    # Create comprehensive update dict with all fields anonymized
                    update_dict = ParticipantAnonymizer._anonymize_all_fields(meeting, name_mapping)
                    
                    if len(update_dict) > 1:  # More than just the flag
                        # Update secondary collection
                        secondary_result = db_client.secondary.update_one(
                            {"meeting_id": meeting_id},
                            {"$set": update_dict}
                        )
                        
                        if secondary_result.modified_count > 0:
                            stats["secondary_updated"] += 1
                            logger.debug(f"Updated secondary collection for meeting {meeting_id} with mapping: {name_mapping}")
                        
                        # Update primary collection (only existing fields + flag)
                        primary_record = db_client.primary.find_one({"meeting_id": meeting_id})
                        if primary_record:
                            primary_update_dict = ParticipantAnonymizer._anonymize_existing_fields_only(
                                primary_record, meeting, name_mapping
                            )
                            
                            primary_result = db_client.primary.update_one(
                                {"meeting_id": meeting_id},
                                {"$set": primary_update_dict}
                            )
                            
                            if primary_result.modified_count > 0:
                                stats["primary_updated"] += 1
                                logger.debug(f"Updated primary collection for meeting {meeting_id}")
                    
                except Exception as e:
                    logger.error(f"Error anonymizing meeting {meeting.get('meeting_id')}: {str(e)}", exc_info=True)
                    stats["errors"] += 1
            
            logger.info(
                f"Anonymization batch complete. Total processed: {stats['total_processed']}, "
                f"Primary updated: {stats['primary_updated']}, "
                f"Secondary updated: {stats['secondary_updated']}, "
                f"Errors: {stats['errors']}"
            )
            
            return stats
            
        except Exception as e:
            logger.critical(f"Critical error during batch anonymization: {str(e)}", exc_info=True)
            stats["errors"] += 1
            return stats
    
    @staticmethod
    def anonymize_single_meeting(meeting_id):
        """
        Anonymize participants for a single meeting if it's older than 90 days.
        Uses comprehensive recursive approach to replace names in all fields.
        
        Args:
            meeting_id: The ID of the meeting to anonymize
            
        Returns:
            bool: True if anonymized, False otherwise
        """
        try:
            # Check secondary collection first (has participant data)
            meeting = db_client.secondary.find_one({"meeting_id": meeting_id})
            if not meeting:
                logger.warning(f"Meeting {meeting_id} not found in secondary collection")
                return False
            
            upload_date = ParticipantAnonymizer._get_processed_date(meeting)
            if not upload_date:
                logger.warning(f"Meeting {meeting_id} has no processed date (processed_timestamp or processed_date)")
                return False
            
            if not ParticipantAnonymizer._is_older_than_90_days(upload_date):
                logger.info(f"Meeting {meeting_id} is not old enough for anonymization")
                return False
            
            # Build deterministic name mapping from this meeting
            name_mapping = ParticipantAnonymizer._build_name_mapping(meeting)
            
            if not name_mapping:
                logger.info(f"Meeting {meeting_id} has no participants to anonymize")
                return False
            
            # Create comprehensive update dict with all fields anonymized
            update_dict = ParticipantAnonymizer._anonymize_all_fields(meeting, name_mapping)
            
            if len(update_dict) <= 1:  # Only has the flag, nothing changed
                logger.info(f"Meeting {meeting_id} had no fields to anonymize")
                return False
            
            # Update secondary collection
            db_client.secondary.update_one(
                {"meeting_id": meeting_id},
                {"$set": update_dict}
            )
            
            # Update primary collection (only existing fields + flag)
            primary_record = db_client.primary.find_one({"meeting_id": meeting_id})
            if primary_record:
                primary_update_dict = ParticipantAnonymizer._anonymize_existing_fields_only(
                    primary_record, meeting, name_mapping
                )
                db_client.primary.update_one(
                    {"meeting_id": meeting_id},
                    {"$set": primary_update_dict}
                )
            
            logger.info(f"Successfully anonymized meeting {meeting_id} with mapping: {name_mapping}")
            return True
            
        except Exception as e:
            logger.error(f"Error anonymizing meeting {meeting_id}: {str(e)}", exc_info=True)
            return False
