#!/usr/bin/env python3
"""
Migration Script: Sentiment Analysis to Contribution Analysis
==============================================================

This script migrates old database records from sentiment analysis structure
to the new contribution analysis structure.

Changes:
1. In participants_involvement: 'behavior' → 'contribution_type'
2. In mim_score: 'participants_sentiment_score' → 'contribution_quality_score'

Usage: python migrate_sentiment_to_contribution.py

Run this script from the project root directory.
"""

import logging
import sys
from datetime import datetime
from pymongo.errors import PyMongoError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'migration_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Mapping from old sentiment-based values to new contribution-based values
SENTIMENT_TO_CONTRIBUTION_MAPPING = {
    # Old sentiment values → New contribution values
    "Good": "Informative",
    "Constructive": "Informative", 
    "Neutral": "Passive",
    "Passive": "Passive",
    "Frustrated": "Needs Review",
    "Anxious": "Needs Review",
    "Assertive": "Informative",
    "Negative": "Needs Review",
    "Bad": "Needs Review",
    # Keep new values as-is
    "Informative": "Informative",
    "Problem-Solving": "Problem-Solving",
    "Procedural": "Procedural",
    "Clarifying": "Clarifying",
    "Acknowledgment": "Acknowledgment",
    "Updates": "Updates",
    "Delegation": "Delegation",
    "Needs Review": "Needs Review",
    "Unclear": "Needs Review",
    "Mixed": "Needs Review",
    "Contradictory": "Needs Review",
    "Off-topic": "Needs Review",
    "Standard": "Informative",
}


def migrate_records():
    """
    Migrate old records from sentiment analysis to contribution analysis.
    """
    try:
        # Import here to ensure config is loaded properly
        from core.database import db_client
        
        logger.info("=" * 70)
        logger.info("Starting Migration: Sentiment Analysis → Contribution Analysis")
        logger.info("=" * 70)
        
        # Count total records
        total_records = db_client.secondary.count_documents({})
        logger.info(f"Total records in database: {total_records}")
        
        # Find records that need migration
        # 1. Records with old 'behavior' field
        # 2. Records with sentiment values in 'contribution_type'
        old_sentiment_values = ["Good", "Constructive", "Neutral", "Frustrated", "Anxious", "Assertive", "Negative", "Bad", "Standard"]
        
        old_field_query = {'participants_involvement.behavior': {'$exists': True}}
        old_values_query = {'participants_involvement.contribution_type': {'$in': old_sentiment_values}}
        
        combined_query = {'$or': [old_field_query, old_values_query]}
        
        old_records_count = db_client.secondary.count_documents(combined_query)
        logger.info(f"Records needing migration: {old_records_count}")
        
        # Also check how many have old field vs old values
        field_count = db_client.secondary.count_documents(old_field_query)
        values_count = db_client.secondary.count_documents(old_values_query)
        logger.info(f"  - With 'behavior' field: {field_count}")
        logger.info(f"  - With sentiment values: {values_count}")
        
        logger.info(f"  - With 'behavior' field: {field_count}")
        logger.info(f"  - With sentiment values: {values_count}")
        
        # Find records with new structure (already migrated)
        new_contribution_values = ["Informative", "Problem-Solving", "Procedural", "Clarifying", 
                                   "Acknowledgment", "Updates", "Delegation", "Needs Review", 
                                   "Unclear", "Mixed", "Contradictory", "Off-topic", "Passive"]
        new_records_query = {
            '$and': [
                {'participants_involvement.contribution_type': {'$exists': True}},
                {'participants_involvement.behavior': {'$exists': False}},
                {'participants_involvement.contribution_type': {'$nin': old_sentiment_values}}
            ]
        }
        new_records_count = db_client.secondary.count_documents(new_records_query)
        logger.info(f"Records already migrated: {new_records_count}")
        
        if old_records_count == 0:
            logger.info("No records to migrate. All records are already updated.")
            return
        
        logger.info(f"\nProceeding to migrate {old_records_count} records...")
        
        # Fetch all records that need migration
        old_records = list(db_client.secondary.find(combined_query))
        
        migrated_count = 0
        failed_count = 0
        failed_ids = []
        
        for record in old_records:
            record_id = record.get('_id')
            meeting_id = record.get('meeting_id', 'N/A')
            
            try:
                logger.info(f"\nProcessing meeting_id: {meeting_id}")
                
                # Prepare update operations
                update_operations = {}
                
                # 1. Migrate participants_involvement: behavior → contribution_type
                # Also convert old sentiment values to new contribution values
                if 'participants_involvement' in record and record['participants_involvement']:
                    for i, participant in enumerate(record['participants_involvement']):
                        old_value = None
                        new_value = None
                        
                        # Handle field rename (behavior → contribution_type)
                        if 'behavior' in participant:
                            old_value = participant['behavior']
                            # Mark old field for removal
                            update_operations[f'participants_involvement.{i}.behavior'] = ""
                        elif 'contribution_type' in participant:
                            old_value = participant['contribution_type']
                        
                        # Convert value from sentiment to contribution terminology
                        if old_value:
                            new_value = SENTIMENT_TO_CONTRIBUTION_MAPPING.get(old_value, "Informative")
                            if new_value != old_value or 'behavior' in participant:
                                update_operations[f'participants_involvement.{i}.contribution_type'] = new_value
                                logger.debug(f"  - Participant '{participant.get('participant_name', 'Unknown')}': '{old_value}' → '{new_value}'")
                
                # 2. Migrate mim_score: participants_sentiment_score → contribution_quality_score
                if 'mim_score' in record and record['mim_score']:
                    mim_score = record['mim_score']
                    if 'participants_sentiment_score' in mim_score:
                        update_operations['mim_score.contribution_quality_score'] = mim_score['participants_sentiment_score']
                        update_operations['mim_score.participants_sentiment_score'] = ""
                        logger.debug(f"  - mim_score: participants_sentiment_score → contribution_quality_score")
                
                if not update_operations:
                    logger.warning(f"  - No changes needed for meeting_id: {meeting_id}")
                    continue
                
                # Perform update
                set_operations = {k: v for k, v in update_operations.items() if not v == ""}
                unset_operations = [k for k, v in update_operations.items() if v == ""]
                
                update_query = {}
                if set_operations:
                    update_query['$set'] = set_operations
                if unset_operations:
                    update_query['$unset'] = {k: "" for k in unset_operations}
                
                result = db_client.secondary.update_one(
                    {'_id': record_id},
                    update_query
                )
                
                if result.modified_count > 0:
                    migrated_count += 1
                    logger.info(f"  ✓ Successfully migrated meeting_id: {meeting_id}")
                else:
                    logger.warning(f"  ⚠ No changes made for meeting_id: {meeting_id}")
                
            except Exception as e:
                failed_count += 1
                failed_ids.append(meeting_id)
                logger.error(f"  ✗ Failed to migrate meeting_id: {meeting_id}")
                logger.error(f"    Error: {str(e)}", exc_info=True)
        
        # Summary
        logger.info("\n" + "=" * 70)
        logger.info("Migration Summary")
        logger.info("=" * 70)
        logger.info(f"Total records processed: {len(old_records)}")
        logger.info(f"Successfully migrated: {migrated_count}")
        logger.info(f"Failed: {failed_count}")
        
        if failed_ids:
            logger.warning(f"\nFailed meeting IDs: {', '.join(failed_ids)}")
        
        # Verification
        logger.info("\n" + "=" * 70)
        logger.info("Verification")
        logger.info("=" * 70)
        
        remaining_old_field = db_client.secondary.count_documents(old_field_query)
        remaining_old_values = db_client.secondary.count_documents(old_values_query)
        remaining_old = db_client.secondary.count_documents(combined_query)
        final_new = db_client.secondary.count_documents(new_records_query)
        
        logger.info(f"Records still with 'behavior' field: {remaining_old_field}")
        logger.info(f"Records still with sentiment values: {remaining_old_values}")
        logger.info(f"Records still needing migration: {remaining_old}")
        logger.info(f"Records fully migrated: {final_new}")
        
        if remaining_old == 0:
            logger.info("\n✓ Migration completed successfully! All records updated.")
        else:
            logger.warning(f"\n⚠ Migration incomplete. {remaining_old} records still need migration.")
        
        logger.info("=" * 70)
        
    except PyMongoError as e:
        logger.critical(f"Database error during migration: {str(e)}", exc_info=True)
        sys.exit(1)
    except Exception as e:
        logger.critical(f"Unexpected error during migration: {str(e)}", exc_info=True)
        sys.exit(1)


def main():
    """
    Main entry point for the migration script.
    """
    try:
        logger.info("Migration script started")
        logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Run migration
        migrate_records()
        
        logger.info(f"\nMigration script completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    except KeyboardInterrupt:
        logger.warning("\n\nMigration interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.critical(f"Fatal error: {str(e)}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
