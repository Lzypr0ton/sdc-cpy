from django.core.management.base import BaseCommand
from django.conf import settings
import os
import shutil
import datetime
from pathlib import Path

class Command(BaseCommand):
    help = 'Backup or restore the training management system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--action',
            choices=['backup', 'restore', 'list'],
            required=True,
            help='Action to perform: backup, restore, or list backups'
        )
        parser.add_argument(
            '--backup-id',
            help='Backup ID to restore from (required for restore action)'
        )

    def handle(self, *args, **options):
        action = options['action']
        backup_id = options['backup_id']

        # Setup paths
        base_dir = Path(settings.BASE_DIR)
        backup_dir = base_dir / 'backups'
        backup_dir.mkdir(exist_ok=True)

        if action == 'backup':
            self.create_backup(base_dir, backup_dir)
        elif action == 'restore':
            if not backup_id:
                self.stdout.write(self.style.ERROR('Backup ID is required for restore action'))
                return
            self.restore_backup(base_dir, backup_dir, backup_id)
        elif action == 'list':
            self.list_backups(backup_dir)

    def create_backup(self, base_dir, backup_dir):
        """Create a new backup"""
        timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_path = backup_dir / f'backup_{timestamp}'
        backup_path.mkdir(exist_ok=True)

        try:
            # Backup database
            db_path = base_dir / 'db.sqlite3'
            if db_path.exists():
                shutil.copy2(db_path, backup_path / 'db.sqlite3')
                self.stdout.write(self.style.SUCCESS(f"Database backed up to {backup_path / 'db.sqlite3'}"))

            # Backup media files
            media_dir = base_dir / 'media'
            if media_dir.exists():
                media_backup = backup_path / 'media'
                shutil.copytree(media_dir, media_backup)
                self.stdout.write(self.style.SUCCESS(f"Media files backed up to {media_backup}"))

            # Backup static files
            static_dir = base_dir / 'static'
            if static_dir.exists():
                static_backup = backup_path / 'static'
                shutil.copytree(static_dir, static_backup)
                self.stdout.write(self.style.SUCCESS(f"Static files backed up to {static_backup}"))

            # Create backup info file
            with open(backup_path / 'backup_info.txt', 'w') as f:
                f.write(f"Backup created at: {datetime.datetime.now()}\n")
                f.write(f"Database size: {os.path.getsize(db_path) if db_path.exists() else 0} bytes\n")
                f.write(f"Media directory size: {self._get_dir_size(media_dir) if media_dir.exists() else 0} bytes\n")
                f.write(f"Static directory size: {self._get_dir_size(static_dir) if static_dir.exists() else 0} bytes\n")

            self.stdout.write(self.style.SUCCESS(f"Backup completed successfully at {backup_path}"))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error creating backup: {str(e)}"))
            if backup_path.exists():
                shutil.rmtree(backup_path)

    def restore_backup(self, base_dir, backup_dir, backup_id):
        """Restore from a backup"""
        backup_path = backup_dir / f'backup_{backup_id}'
        if not backup_path.exists():
            self.stdout.write(self.style.ERROR(f"Backup {backup_id} not found"))
            return

        try:
            # Restore database
            db_backup = backup_path / 'db.sqlite3'
            if db_backup.exists():
                shutil.copy2(db_backup, base_dir / 'db.sqlite3')
                self.stdout.write(self.style.SUCCESS(f"Database restored from {db_backup}"))

            # Restore media files
            media_backup = backup_path / 'media'
            if media_backup.exists():
                media_dir = base_dir / 'media'
                if media_dir.exists():
                    shutil.rmtree(media_dir)
                shutil.copytree(media_backup, media_dir)
                self.stdout.write(self.style.SUCCESS(f"Media files restored from {media_backup}"))

            # Restore static files
            static_backup = backup_path / 'static'
            if static_backup.exists():
                static_dir = base_dir / 'static'
                if static_dir.exists():
                    shutil.rmtree(static_dir)
                shutil.copytree(static_backup, static_dir)
                self.stdout.write(self.style.SUCCESS(f"Static files restored from {static_backup}"))

            self.stdout.write(self.style.SUCCESS(f"Restore completed successfully from {backup_path}"))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error restoring backup: {str(e)}"))

    def list_backups(self, backup_dir):
        """List all available backups"""
        backups = []
        for item in backup_dir.iterdir():
            if item.is_dir() and item.name.startswith('backup_'):
                backup_info = {
                    'id': item.name.replace('backup_', ''),
                    'path': item,
                    'size': self._get_dir_size(item)
                }
                backups.append(backup_info)

        if not backups:
            self.stdout.write(self.style.WARNING("No backups found"))
            return

        self.stdout.write("\nAvailable backups:")
        for backup in sorted(backups, key=lambda x: x['id'], reverse=True):
            self.stdout.write(f"ID: {backup['id']}")
            self.stdout.write(f"Size: {backup['size'] / 1024 / 1024:.2f} MB")
            self.stdout.write(f"Path: {backup['path']}\n")

    def _get_dir_size(self, path):
        """Calculate total size of a directory"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(path):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                total_size += os.path.getsize(fp)
        return total_size 