import sqlite3
from datetime import datetime
from pathlib import Path
from django.conf import settings
from django.db import connection
from django.core.management.base import BaseCommand, CommandError
from kiosk.models import KioskSettings

# Schema copied verbatim from a database built by BaronPay's own migrations
# (github.com/lonk42/BaronPay @ 0a65aaa, kiosk migrations 0001-0003). Keeping the
# DDL literal means the exported file is byte-for-byte the shape that codebase
# expects, rather than whatever our models happen to generate today.
BARONPAY_SCHEMA = [
    'CREATE TABLE "kiosk_product" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(100) NOT NULL, '
    '"price" decimal NOT NULL, "enabled" bool NOT NULL, "notes" varchar(1024) NOT NULL, '
    '"discount_text" varchar(100) NOT NULL, "thumbnail_file" varchar(2048) NOT NULL, '
    '"ordering_priority" integer NOT NULL)',

    'CREATE TABLE "kiosk_card" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "card_number" varchar(20) NOT NULL, '
    '"alias" varchar(64) NOT NULL, "alias_required" bool NOT NULL, "datetime_created" datetime NOT NULL, '
    '"last_scanned" datetime NULL)',

    'CREATE TABLE "kiosk_kiosksettings" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, '
    '"prompt_question" varchar(256) NOT NULL, "prompt_new_cards" bool NOT NULL)',

    'CREATE TABLE "kiosk_cart" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "datetime_created" datetime NOT NULL, '
    '"datetime_completed" datetime NULL, "completion_status" varchar(64) NOT NULL, '
    '"card_id" bigint NULL REFERENCES "kiosk_card" ("id") DEFERRABLE INITIALLY DEFERRED)',

    'CREATE TABLE "kiosk_cartitem" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "removed" bool NOT NULL, '
    '"price" decimal NOT NULL, "datetime_created" datetime NOT NULL, '
    '"cart_id" bigint NOT NULL REFERENCES "kiosk_cart" ("id") DEFERRABLE INITIALLY DEFERRED, '
    '"product_id" bigint NOT NULL REFERENCES "kiosk_product" ("id") DEFERRABLE INITIALLY DEFERRED)',

    'CREATE INDEX "kiosk_cart_card_id_ae37a6a2" ON "kiosk_cart" ("card_id")',
    'CREATE INDEX "kiosk_cartitem_cart_id_67eef4a6" ON "kiosk_cartitem" ("cart_id")',
    'CREATE INDEX "kiosk_cartitem_product_id_feae136e" ON "kiosk_cartitem" ("product_id")',
]

# Only the columns BaronPay knows about. NibblePay's additions - Card.balance,
# Card.last_billed_date, Cart.user and Cart.billed - have no counterpart there
# and are deliberately left out, so the export cannot surprise a reader written
# against that schema.
TABLE_COLUMNS = [
    ('kiosk_product', ['id', 'name', 'price', 'enabled', 'notes', 'discount_text', 'thumbnail_file', 'ordering_priority']),
    ('kiosk_card', ['id', 'card_number', 'alias', 'alias_required', 'datetime_created', 'last_scanned']),
    ('kiosk_kiosksettings', ['id', 'prompt_question', 'prompt_new_cards']),
    ('kiosk_cart', ['id', 'datetime_created', 'datetime_completed', 'completion_status', 'card_id']),
    ('kiosk_cartitem', ['id', 'removed', 'price', 'datetime_created', 'cart_id', 'product_id']),
]


class Command(BaseCommand):
    help = 'Exports the kiosk data as a SQLite database matching the BaronPay schema'

    def add_arguments(self, parser):
        parser.add_argument(
            '--output-dir',
            type=str,
            default=None,
            help='Directory to write the export into (default: <project>/exports)',
        )
        parser.add_argument(
            '--output',
            type=str,
            default=None,
            help='Exact file to write, overrides --output-dir and the timestamped name',
        )

    def handle(self, *args, **options):
        if 'sqlite3' not in settings.DATABASES['default']['ENGINE']:
            raise CommandError('export_baronpay only supports SQLite sources')

        if options['output']:
            export_path = Path(options['output'])
            export_path.parent.mkdir(parents=True, exist_ok=True)
        else:
            output_dir = Path(options['output_dir']) if options['output_dir'] else Path(settings.BASE_DIR) / 'exports'
            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d-%H%M%S')
            export_path = output_dir / ('baronpay-%s.sqlite3' % timestamp)
            attempt = 2
            while export_path.exists():
                export_path = output_dir / ('baronpay-%s-%d.sqlite3' % (timestamp, attempt))
                attempt += 1

        if export_path.exists():
            export_path.unlink()

        destination = sqlite3.connect(export_path)
        try:
            for statement in BARONPAY_SCHEMA:
                destination.execute(statement)

            counts = {}
            for table, columns in TABLE_COLUMNS:
                counts[table] = self.copy_table(destination, table, columns)

            # The settings row is created lazily, so a kiosk that has never opened
            # the settings page would otherwise export an empty table. Write the
            # defaults instead of mutating the live database just to fill it in.
            if counts['kiosk_kiosksettings'] == 0:
                destination.execute(
                    'INSERT INTO "kiosk_kiosksettings" ("id", "prompt_question", "prompt_new_cards") '
                    'VALUES (1, ?, 0)',
                    [KioskSettings._meta.get_field('prompt_question').default],
                )
                counts['kiosk_kiosksettings'] = 1

            destination.commit()
            self.verify(destination, counts)
        finally:
            destination.close()

        self.stdout.write(self.style.SUCCESS('Export written: %s' % export_path))
        for table, _ in TABLE_COLUMNS:
            self.stdout.write('  %-22s %6d rows' % (table, counts[table]))

        self.stdout.write('')
        self.stdout.write(
            'Card balances are not part of the BaronPay schema and are not included '
            'in this file.'
        )

    def copy_table(self, destination, table, columns):
        """Copy one table across, taking only the columns BaronPay defines"""
        column_sql = ', '.join('"%s"' % c for c in columns)
        placeholders = ', '.join(['?'] * len(columns))

        with connection.cursor() as cursor:
            cursor.execute('SELECT %s FROM "%s" ORDER BY id' % (column_sql, table))
            rows = cursor.fetchall()

        destination.executemany(
            'INSERT INTO "%s" (%s) VALUES (%s)' % (table, column_sql, placeholders),
            rows,
        )
        return len(rows)

    def verify(self, destination, counts):
        """Confirm the export is sound before reporting success"""
        integrity = destination.execute('PRAGMA integrity_check').fetchone()[0]
        if integrity != 'ok':
            raise CommandError('Export failed its integrity check: %s' % integrity)

        broken = destination.execute('PRAGMA foreign_key_check').fetchall()
        if broken:
            raise CommandError('Export has %d broken foreign key reference(s)' % len(broken))

        # Every table BaronPay expects must exist, even when it has no rows
        present = {
            row[0] for row in
            destination.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'kiosk%'")
        }
        expected = {table for table, _ in TABLE_COLUMNS}
        missing = expected - present
        if missing:
            raise CommandError('Export is missing table(s): %s' % ', '.join(sorted(missing)))

        # ... and nothing else, or it is not a BaronPay-shaped database
        extra = present - expected
        if extra:
            raise CommandError('Export contains unexpected table(s): %s' % ', '.join(sorted(extra)))

        for table, _ in TABLE_COLUMNS:
            written = destination.execute('SELECT COUNT(*) FROM "%s"' % table).fetchone()[0]
            if written != counts[table]:
                raise CommandError(
                    '%s: expected %d rows, export holds %d' % (table, counts[table], written)
                )

        self.stdout.write('Verified: integrity ok, foreign keys intact, schema matches BaronPay')
