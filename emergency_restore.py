"""
Emergency Restore Script
Use this when you need to quickly restore the latest backup
"""

from db_backup import MongoDBBackup
import os
import sys

def get_latest_backup():
    """Find the most recent backup"""
    backup_tool = MongoDBBackup()
    backups = backup_tool.list_backups()
    backup_tool.close()
    
    if not backups:
        return None
    
    # Sort by timestamp (assuming backup names include timestamps)
    backups.sort(key=lambda x: x['metadata'].get('backup_timestamp', ''), reverse=True)
    return backups[0]

def emergency_restore():
    """Restore from the latest backup"""
    try:
        print("\n" + "="*60)
        print("⚠️  EMERGENCY RESTORE PROCEDURE ⚠️")
        print("="*60 + "\n")
        
        # Find latest backup
        latest = get_latest_backup()
        
        if not latest:
            print("❌ No backups found!")
            print("Cannot proceed with restore.")
            return False
        
        print(f"Latest backup found:")
        print(f"  📦 Name: {latest['name']}")
        print(f"  📅 Date: {latest['metadata'].get('backup_timestamp')}")
        print(f"  📊 Collections: {latest['metadata'].get('collections_backed_up')}")
        print(f"  📄 Documents: {latest['metadata'].get('total_documents')}")
        print()
        
        # Confirmation
        print("⚠️  WARNING: This will DROP all existing collections and restore from backup!")
        confirm = input("Type 'RESTORE' to proceed: ")
        
        if confirm != 'RESTORE':
            print("\n❌ Restore cancelled.")
            return False
        
        # Perform restore
        print("\n🔄 Restoring database...")
        backup_tool = MongoDBBackup()
        backup_tool.restore_all_collections(latest['path'], drop_existing=True)
        backup_tool.close()
        
        print("\n✅ RESTORE COMPLETED!")
        print("="*60 + "\n")
        return True
        
    except Exception as e:
        print(f"\n❌ RESTORE FAILED: {str(e)}")
        print("="*60 + "\n")
        return False

if __name__ == '__main__':
    success = emergency_restore()
    sys.exit(0 if success else 1)
