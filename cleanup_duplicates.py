"""
Utility to clean up duplicate sessions.

This script identifies and removes duplicate sessions with the same name,
keeping only the most recent one.
"""

import sys
from pathlib import Path
from collections import defaultdict
from datetime import datetime

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / 'backend'))

from models.database import get_db, init_db
from models.session import list_sessions, delete_session


def find_duplicates():
    """Find duplicate sessions by name (case-insensitive)."""
    sessions = list_sessions()
    
    # Group sessions by lowercase name
    groups = defaultdict(list)
    for session in sessions:
        groups[session.name.lower()].append(session)
    
    # Find groups with duplicates
    duplicates = {name: sessions for name, sessions in groups.items() if len(sessions) > 1}
    
    return duplicates


def cleanup_duplicates(dry_run=True):
    """
    Remove duplicate sessions, keeping the most recent one.
    
    Args:
        dry_run: If True, only show what would be deleted without actually deleting
    """
    print("\n🔍 Checking for duplicate sessions...\n")
    
    duplicates = find_duplicates()
    
    if not duplicates:
        print("✅ No duplicate sessions found!\n")
        return
    
    print(f"⚠️  Found {len(duplicates)} groups with duplicates:\n")
    
    total_to_delete = 0
    
    for name, sessions in duplicates.items():
        print(f"📁 '{sessions[0].name}' ({len(sessions)} sessions):")
        
        # Sort by created_at, newest first
        sessions.sort(key=lambda s: s.created_at, reverse=True)
        
        # Keep the newest, mark rest for deletion
        keep = sessions[0]
        to_delete = sessions[1:]
        
        print(f"   ✅ KEEP: ID={keep.id}, Created={keep.created_at}, Status={keep.status}")
        
        for session in to_delete:
            total_to_delete += 1
            status_emoji = "🗑️ " if dry_run else "❌"
            print(f"   {status_emoji} DELETE: ID={session.id}, Created={session.created_at}, Status={session.status}")
            
            if not dry_run:
                try:
                    delete_session(session.id)
                    print(f"      → Deleted successfully")
                except Exception as e:
                    print(f"      → Error: {e}")
        
        print()
    
    print("=" * 60)
    
    if dry_run:
        print(f"\n📊 Summary: Would delete {total_to_delete} duplicate session(s)")
        print(f"\n💡 Run with --execute to actually delete duplicates\n")
    else:
        print(f"\n✅ Deleted {total_to_delete} duplicate session(s)\n")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Clean up duplicate wedding photo sessions'
    )
    parser.add_argument(
        '--execute',
        action='store_true',
        help='Actually delete duplicates (default is dry-run)'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List all sessions'
    )
    
    args = parser.parse_args()
    
    # Initialize database
    init_db()
    
    if args.list:
        print("\n📋 All Sessions:\n")
        sessions = list_sessions()
        for session in sessions:
            print(f"  • {session.name}")
            print(f"    ID: {session.id}")
            print(f"    Created: {session.created_at}")
            print(f"    Status: {session.status}")
            print(f"    Photos: {session.total_photos or 0}")
            print()
        print(f"Total: {len(sessions)} session(s)\n")
    else:
        cleanup_duplicates(dry_run=not args.execute)


if __name__ == '__main__':
    main()
