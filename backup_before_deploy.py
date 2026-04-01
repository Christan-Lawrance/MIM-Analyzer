"""
Quick backup script to run before deployment
"""
from pathlib import Path
from datetime import datetime
from db_backup import MongoDBBackup

def main():
    print("\n" + "="*60)
    print("PRE-DEPLOYMENT BACKUP")
    print("="*60 + "\n")
    
    # Create timestamped backup directory
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = Path('backups') / f'backup_{timestamp}'
    
    try:
        print("Creating backup before deployment...\n")
        
        # Initialize backup tool
        backup_tool = MongoDBBackup()
        
        # Perform backup (uses the correct method name: 'backup')
        stats = backup_tool.backup(backup_dir)
        
        # Success message
        print(f"\n{'='*60}")
        print("✅ BACKUP COMPLETED SUCCESSFULLY!")
        print(f"{'='*60}")
        print(f"\nBackup Location: {backup_dir}")
        print(f"Total Documents: {sum(stats.values())}")
        print(f"\nYou can now proceed with deployment.")
        print(f"{'='*60}\n")
        
        backup_tool.close()
        
    except Exception as e:
        print(f"\n❌ BACKUP FAILED: {e}\n")
        print("⚠️  DO NOT PROCEED WITH DEPLOYMENT!")
        print("="*60 + "\n")
        exit(1)

if __name__ == '__main__':
    main()