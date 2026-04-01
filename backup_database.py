#!/usr/bin/env python3
"""
Database Backup Script
======================

This script creates a backup of the secondary_insights collection before migration.

Usage: python backup_database.py

The backup will be saved as a JSON file with a timestamp.
"""

import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from pymongo.errors import PyMongoError
from bson import ObjectId

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def json_serializer(obj):
    """Custom JSON serializer for MongoDB objects."""
    if isinstance(obj, ObjectId):
        return str(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


def backup_secondary_insights():
    """
    Create a backup of the secondary_insights collection.
    
    Returns:
        str: Path to the backup file if successful, None otherwise
    """
    try:
        # Import database connection
        from core.database import get_db
        
        logger.info("Connecting to database...")
        db = get_db()
        collection = db['secondary_insights']
        
        # Count total records
        total_records = collection.count_documents({})
        logger.info(f"Found {total_records} records to backup")
        
        if total_records == 0:
            logger.warning("No records found in secondary_insights collection!")
            return None
        
        # Fetch all records
        logger.info("Fetching all records...")
        records = list(collection.find())
        
        # Create backup directory if it doesn't exist
        backup_dir = Path("db_backups")
        backup_dir.mkdir(exist_ok=True)
        
        # Generate backup filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = backup_dir / f"secondary_insights_backup_{timestamp}.json"
        
        # Save backup
        logger.info(f"Writing backup to {backup_file}...")
        with open(backup_file, 'w', encoding='utf-8') as f:
            json.dump(records, f, indent=2, default=json_serializer, ensure_ascii=False)
        
        logger.info("=" * 60)
        logger.info("✓ BACKUP COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)
        logger.info(f"Backup file: {backup_file}")
        logger.info(f"Total records backed up: {total_records}")
        logger.info(f"File size: {backup_file.stat().st_size / (1024*1024):.2f} MB")
        logger.info("=" * 60)
        
        return str(backup_file)
        
    except ImportError as e:
        logger.error(f"Failed to import database module: {e}")
        logger.error("Make sure you're running this from the project root directory")
        return None
    except PyMongoError as e:
        logger.error(f"Database error during backup: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error during backup: {e}")
        logger.exception("Full traceback:")
        return None


def restore_from_backup(backup_file):
    """
    Restore the secondary_insights collection from a backup file.
    
    Args:
        backup_file (str): Path to the backup JSON file
        
    Returns:
        bool: True if restore was successful, False otherwise
    """
    try:
        from core.database import get_db
        
        backup_path = Path(backup_file)
        if not backup_path.exists():
            logger.error(f"Backup file not found: {backup_file}")
            return False
        
        logger.info(f"Loading backup from {backup_file}...")
        with open(backup_path, 'r', encoding='utf-8') as f:
            records = json.load(f)
        
        logger.info(f"Loaded {len(records)} records from backup")
        
        # Convert string IDs back to ObjectId
        for record in records:
            if '_id' in record and isinstance(record['_id'], str):
                record['_id'] = ObjectId(record['_id'])
        
        logger.info("Connecting to database...")
        db = get_db()
        collection = db['secondary_insights']
        
        # Ask for confirmation before restoring
        logger.warning("=" * 60)
        logger.warning("WARNING: This will DELETE all current records and restore from backup!")
        logger.warning("=" * 60)
        response = input("Are you sure you want to continue? (yes/no): ").strip().lower()
        
        if response != 'yes':
            logger.info("Restore cancelled by user")
            return False
        
        # Delete existing records
        logger.info("Deleting current records...")
        delete_result = collection.delete_many({})
        logger.info(f"Deleted {delete_result.deleted_count} records")
        
        # Insert backup records
        logger.info("Inserting backup records...")
        insert_result = collection.insert_many(records)
        logger.info(f"Inserted {len(insert_result.inserted_ids)} records")
        
        logger.info("=" * 60)
        logger.info("✓ RESTORE COMPLETED SUCCESSFULLY")
        logger.info("=" * 60)
        logger.info(f"Records restored: {len(insert_result.inserted_ids)}")
        logger.info("=" * 60)
        
        return True
        
    except Exception as e:
        logger.error(f"Error during restore: {e}")
        logger.exception("Full traceback:")
        return False


def list_backups():
    """List all available backup files."""
    backup_dir = Path("db_backups")
    
    if not backup_dir.exists():
        logger.info("No backup directory found")
        return []
    
    backups = sorted(backup_dir.glob("secondary_insights_backup_*.json"), reverse=True)
    
    if not backups:
        logger.info("No backup files found")
        return []
    
    logger.info("=" * 60)
    logger.info("AVAILABLE BACKUPS")
    logger.info("=" * 60)
    
    for i, backup in enumerate(backups, 1):
        size_mb = backup.stat().st_size / (1024 * 1024)
        mtime = datetime.fromtimestamp(backup.stat().st_mtime)
        logger.info(f"{i}. {backup.name}")
        logger.info(f"   Size: {size_mb:.2f} MB | Modified: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
    
    logger.info("=" * 60)
    return backups


def main():
    """Main function to handle command-line usage."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Backup and restore MongoDB collections')
    parser.add_argument('action', choices=['backup', 'restore', 'list'],
                       help='Action to perform: backup, restore, or list backups')
    parser.add_argument('--file', type=str,
                       help='Backup file to restore from (required for restore action)')
    
    args = parser.parse_args()
    
    if args.action == 'backup':
        backup_file = backup_secondary_insights()
        if backup_file:
            logger.info("\nYou can now safely run the migration script:")
            logger.info("python migrate_sentiment_to_contribution.py")
            sys.exit(0)
        else:
            logger.error("Backup failed!")
            sys.exit(1)
            
    elif args.action == 'list':
        list_backups()
        sys.exit(0)
        
    elif args.action == 'restore':
        if not args.file:
            logger.error("Please specify a backup file with --file option")
            logger.info("\nAvailable backups:")
            backups = list_backups()
            if backups:
                logger.info("\nExample usage:")
                logger.info(f"python backup_database.py restore --file {backups[0]}")
            sys.exit(1)
        
        success = restore_from_backup(args.file)
        sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
