import json
import argparse
from pathlib import Path
from datetime import datetime
from typing import List, Dict
from pymongo import MongoClient

# Import your existing config that handles Key Vault
from config import Config

class MongoDBBackup:
    """MongoDB backup and restore utility for MIM Analyzer"""
    
    def __init__(self, uri: str = None, database: str = None):
        # Use Config class that loads from Azure Key Vault
        self.uri = uri or Config.MONGO_URI
        self.database_name = database or Config.MONGO_DB_NAME
        
        print(f"Connecting to: {self.uri[:50]}...")  # Debug line
        
        self.client = MongoClient(self.uri)
        self.db = self.client[self.database_name]
        
        # Collections to backup
        self.collections = [
            'primary_insights',
            'secondary_insights', 
            'user_details',
            'regions_accounts'
        ]
    
    # ...rest of the code stays the same...
    
    def backup(self, backup_dir: Path) -> Dict[str, int]:
        """
        Backup all collections to JSON files
        
        Args:
            backup_dir: Directory to store backup files
            
        Returns:
            Dict with collection names and document counts
        """
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        backup_stats = {}
        
        for collection_name in self.collections:
            collection = self.db[collection_name]
            documents = list(collection.find())
            
            # Convert ObjectId to string for JSON serialization
            for doc in documents:
                if '_id' in doc:
                    doc['_id'] = str(doc['_id'])
            
            # Save to JSON file
            output_file = backup_dir / f"{collection_name}.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(documents, f, indent=2, default=str)
            
            backup_stats[collection_name] = len(documents)
            print(f"✓ Backed up {collection_name} ({len(documents)} documents)")
        
        # Save metadata
        metadata = {
            'timestamp': datetime.now().isoformat(),
            'database': self.database_name,
            'collections': backup_stats,
            'total_documents': sum(backup_stats.values())
        }
        
        metadata_file = backup_dir / 'backup_metadata.json'
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
        
        return backup_stats
    
    def restore(self, backup_dir: Path, drop_existing: bool = False) -> Dict[str, int]:
        """
        Restore collections from JSON backup files
        
        Args:
            backup_dir: Directory containing backup files
            drop_existing: If True, drop existing collections before restore
            
        Returns:
            Dict with collection names and restored document counts
        """
        if not backup_dir.exists():
            raise FileNotFoundError(f"Backup directory not found: {backup_dir}")
        
        restore_stats = {}
        
        for collection_name in self.collections:
            backup_file = backup_dir / f"{collection_name}.json"
            
            if not backup_file.exists():
                print(f"⚠ Skipping {collection_name} (backup file not found)")
                continue
            
            collection = self.db[collection_name]
            
            # Drop existing collection if requested
            if drop_existing:
                collection.drop()
                print(f"✓ Dropped existing {collection_name}")
            
            # Load backup data
            with open(backup_file, 'r', encoding='utf-8') as f:
                documents = json.load(f)
            
            if documents:
                # Remove _id if it's a string (will be auto-generated)
                for doc in documents:
                    if '_id' in doc and isinstance(doc['_id'], str):
                        del doc['_id']
                
                # Insert documents
                result = collection.insert_many(documents)
                restore_stats[collection_name] = len(result.inserted_ids)
                print(f"✓ Restored {collection_name} ({len(result.inserted_ids)} documents)")
            else:
                restore_stats[collection_name] = 0
                print(f"✓ {collection_name} was empty in backup")
        
        return restore_stats
    
    def list_backups(self, base_dir: Path = Path("backups")) -> List[Path]:
        """List all available backups"""
        if not base_dir.exists():
            return []
        
        backups = [d for d in base_dir.iterdir() if d.is_dir() and d.name.startswith('backup_')]
        return sorted(backups, reverse=True)  # Newest first
    
    def get_backup_info(self, backup_dir: Path) -> Dict:
        """Get metadata about a backup"""
        metadata_file = backup_dir / 'backup_metadata.json'
        
        if metadata_file.exists():
            with open(metadata_file, 'r') as f:
                return json.load(f)
        
        return {}
    
    def close(self):
        """Close MongoDB connection"""
        self.client.close()


def main():
    """CLI interface for backup/restore operations"""
    parser = argparse.ArgumentParser(description='MongoDB Backup & Restore for MIM Analyzer')
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Create a backup')
    backup_parser.add_argument('--output-dir', type=str, help='Custom backup directory')
    
    # Restore command
    restore_parser = subparsers.add_parser('restore', help='Restore from backup')
    restore_parser.add_argument('--backup-dir', type=str, required=True, help='Backup directory to restore from')
    restore_parser.add_argument('--drop-existing', action='store_true', help='Drop existing collections before restore')
    
    # List command
    list_parser = subparsers.add_parser('list', help='List available backups')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    backup_tool = MongoDBBackup()
    
    try:
        if args.command == 'backup':
            # Create backup
            if args.output_dir:
                backup_dir = Path(args.output_dir)
            else:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_dir = Path('backups') / f'backup_{timestamp}'
            
            print(f"\n=== Creating Backup ===")
            print(f"Location: {backup_dir}\n")
            
            stats = backup_tool.backup(backup_dir)
            
            print(f"\n✓ Backup completed successfully!")
            print(f"Total documents backed up: {sum(stats.values())}")
            print(f"Location: {backup_dir}")
        
        elif args.command == 'restore':
            # Restore from backup
            backup_dir = Path(args.backup_dir)
            
            print(f"\n=== Restoring from Backup ===")
            print(f"Source: {backup_dir}")
            
            # Show backup info
            info = backup_tool.get_backup_info(backup_dir)
            if info:
                print(f"Backup Date: {info.get('timestamp', 'Unknown')}")
                print(f"Total Documents: {info.get('total_documents', 'Unknown')}\n")
            
            if args.drop_existing:
                print("⚠ WARNING: Existing collections will be DROPPED!\n")
            
            # Confirm
            response = input("Proceed with restore? (yes/no): ")
            if response.lower() != 'yes':
                print("Restore cancelled.")
                return
            
            stats = backup_tool.restore(backup_dir, drop_existing=args.drop_existing)
            
            print(f"\n✓ Restore completed successfully!")
            print(f"Total documents restored: {sum(stats.values())}")
        
        elif args.command == 'list':
            # List available backups
            backups = backup_tool.list_backups()
            
            if not backups:
                print("No backups found.")
                return
            
            print(f"\n=== Available Backups ===\n")
            
            for backup_dir in backups:
                info = backup_tool.get_backup_info(backup_dir)
                print(f"📁 {backup_dir.name}")
                if info:
                    print(f"   Date: {info.get('timestamp', 'Unknown')}")
                    print(f"   Documents: {info.get('total_documents', 'Unknown')}")
                print()
    
    finally:
        backup_tool.close()


if __name__ == '__main__':
    main()