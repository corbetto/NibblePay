import sqlite3
from datetime import datetime
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Creates a timestamped backup of the SQLite database, safe to run while the kiosk is live'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output-dir',
            type=str,
            default=None,
            help='Directory to write backups into (default: <project>/backups)',
        )
        parser.add_argument(
            '--keep',
            type=int,
            default=30,
            help='Number of recent backups to keep, oldest are deleted (default: 30, use 0 to keep all)',
        )

    def handle(self, *args, **options):
        db_settings = settings.DATABASES['default']
        if 'sqlite3' not in db_settings['ENGINE']:
            raise CommandError('backup_db only supports SQLite (found %s)' % db_settings['ENGINE'])

        source_path = Path(db_settings['NAME'])
        if not source_path.exists():
            raise CommandError('Database file not found: %s' % source_path)

        output_dir = Path(options['output_dir']) if options['output_dir'] else Path(settings.BASE_DIR) / 'backups'
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        backup_path = output_dir / ('nibblepay-%s.sqlite3' % timestamp)

        # Two runs inside the same second must not overwrite each other
        attempt = 2
        while backup_path.exists():
            backup_path = output_dir / ('nibblepay-%s-%d.sqlite3' % (timestamp, attempt))
            attempt += 1

        # sqlite3's online backup API takes a consistent snapshot even while the
        # kiosk is mid-write, which a plain file copy cannot guarantee
        self.stdout.write('Backing up %s...' % source_path)
        source = sqlite3.connect('file:%s?mode=ro' % source_path.as_posix(), uri=True)
        try:
            destination = sqlite3.connect(backup_path)
            try:
                source.backup(destination)
            finally:
                destination.close()
        finally:
            source.close()

        self.verify(backup_path)

        size_mb = backup_path.stat().st_size / (1024 * 1024)
        self.stdout.write(self.style.SUCCESS(
            'Backup written: %s (%.2f MB)' % (backup_path, size_mb)
        ))

        self.prune(output_dir, options['keep'])

    def verify(self, backup_path):
        """Read the backup back and make sure SQLite considers it sound"""
        check = sqlite3.connect(backup_path)
        try:
            result = check.execute('PRAGMA integrity_check').fetchone()[0]
            if result != 'ok':
                raise CommandError('Backup failed its integrity check: %s' % result)
            tables = check.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'kiosk_%'"
            ).fetchone()[0]
            if not tables:
                raise CommandError('Backup contains no kiosk tables, refusing to report success')
            cards = check.execute('SELECT COUNT(*) FROM kiosk_card').fetchone()[0]
            carts = check.execute('SELECT COUNT(*) FROM kiosk_cart').fetchone()[0]
            payments = check.execute('SELECT COUNT(*) FROM kiosk_payment').fetchone()[0]
        finally:
            check.close()

        self.stdout.write('Verified: integrity ok, %d cards, %d carts, %d payments' % (cards, carts, payments))

    def prune(self, output_dir, keep):
        """Delete the oldest backups, keeping the most recent `keep` of them"""
        if keep <= 0:
            return

        backups = sorted(output_dir.glob('nibblepay-*.sqlite3'), key=lambda p: p.stat().st_mtime)
        stale = backups[:-keep] if len(backups) > keep else []
        for old_backup in stale:
            old_backup.unlink()
            self.stdout.write(self.style.WARNING('Removed old backup: %s' % old_backup.name))

        self.stdout.write('%d backup(s) retained in %s' % (len(backups) - len(stale), output_dir))
