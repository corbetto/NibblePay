# NibblePay

![Version](https://img.shields.io/badge/version-1.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.11-blue.svg)
![Django](https://img.shields.io/badge/django-5.2-green.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

A self-service point-of-sale kiosk web application built with Django. Designed for touchless checkout using RFID card readers configured as USB HID devices. Data is stored locally in SQLite with admin access via Django admin.

## Dependencies

- Python 3.11
- Django 5.2
- django-tailwind

## Setup

1. Clone the repository:

```powershell
git clone <repo_url>
cd NibblePay
```

2. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```powershell
pip install -r requirements.txt
```

4. Enter the Django project folder:

```powershell
cd webapp
```

5. Apply migrations:

```powershell
python manage.py migrate
```

6. Create a superuser for admin access:

```powershell
python manage.py createsuperuser
```

7. Build Tailwind CSS assets:

```powershell
python manage.py tailwind build
python manage.py collectstatic --noinput
```

8. Start the development server:

```powershell
python manage.py runserver
```

Open in browser:

- Kiosk: `http://127.0.0.1:8000/`
- Admin: `http://127.0.0.1:8000/admin/`

## Demo Data

Populate the database with sample products and sales data for testing:

```powershell
python manage.py populate_products
python manage.py populate_sales_data
```

## Card Balances

A card's balance is shown from the cardholder's point of view, in the kiosk and
the admin alike:

- **Negative, red** (`-$12.50`) — the cardholder owes $12.50 for items taken
- **Positive, green** (`$7.25`) — the cardholder has $7.25 of credit left
- Buying an item moves the balance down, making a payment moves it up

Internally the `Card.balance` column stores the *amount owed*, so it carries the
opposite sign to what is displayed. Anything shown to a person should go through
`Card.display_balance` or `Card.formatted_balance`, which apply the flip in one
place. The billing CSV export follows the displayed convention: a card owing
$12.50 exports as `-12.50`.

## Admin Panel

Access the admin panel at `http://127.0.0.1:8000/admin/`.

### Billing Export
Go to **Cards**, select the cards to bill, and choose **"Export balances for billing"** from the Actions dropdown. Downloads a CSV with each card's number, alias, and current balance. A negative balance is an amount owed, so a card owing $12.50 exports as `-12.50`. Each exported card is stamped with today's date as `last_billed_date`.

### Transaction Export
Go to **Carts** and use one of the two Actions:
- **Export selected transactions to CSV** — exports only the selected carts
- **Export entire database to CSV** — exports all transactions regardless of status

### Payment History
Go to **Payments** to see a full log of all payments made against cards, including amount, date, and optional notes.

### Card History
Open any card record to see its full **Purchase History** and **Payment History** inline.

### Daily Sales Summary
Available from the admin home page — shows sales grouped by day with per-product counts and revenue.

## Backups

The SQLite database holds every card balance, purchase and payment, and it is the
only copy. Back it up on a schedule.

```powershell
cd webapp
python manage.py backup_db
```

This writes a timestamped snapshot to `webapp/backups/` (for example
`nibblepay-20260916-210958.sqlite3`), reads it back to confirm SQLite reports
`integrity ok`, prints the card/cart/payment counts it contains, and deletes all
but the 30 most recent snapshots.

It is safe to run while the kiosk is serving customers — it uses SQLite's online
backup API, which takes a consistent snapshot even mid-write. A plain file copy
of a live database can be silently corrupt, so do not use `copy` or `robocopy`
for this.

Options:

```powershell
python manage.py backup_db --output-dir D:\nibblepay-backups   # write somewhere else
python manage.py backup_db --keep 90                           # retain more snapshots
python manage.py backup_db --keep 0                            # never delete old ones
```

### Scheduling a nightly backup

Backups on the same disk do not protect against that disk failing. Point
`--output-dir` at a network share or external drive, and register a scheduled
task that runs nightly:

```powershell
$action = New-ScheduledTaskAction -Execute "C:\path\to\NibblePay\.venv\Scripts\python.exe" `
    -Argument "manage.py backup_db --output-dir D:\nibblepay-backups" `
    -WorkingDirectory "C:\path\to\NibblePay\webapp"
$trigger = New-ScheduledTaskTrigger -Daily -At 2am
Register-ScheduledTask -TaskName "NibblePay Backup" -Action $action -Trigger $trigger
```

Check the backup directory occasionally to confirm snapshots are still appearing —
a backup job that quietly stopped working is worse than none, because it is trusted.

### Restoring

Restoring overwrites live data, so it is deliberately a manual step:

1. Stop the server.
2. Move the current database aside rather than deleting it — it is your last
   resort if the backup turns out to be older than you thought:

   ```powershell
   Move-Item webapp\db.sqlite3 webapp\db.sqlite3.broken
   ```

3. Copy the chosen snapshot into place:

   ```powershell
   Copy-Item webapp\backups\nibblepay-20260916-210958.sqlite3 webapp\db.sqlite3
   ```

4. Confirm the schema matches the code, then start the server:

   ```powershell
   cd webapp
   python manage.py migrate
   python manage.py runserver
   ```

Anything that happened between the snapshot and the restore is lost, which is why
the backup interval is the real decision here.

## Updating a Live Installation

Migrations are committed to the repository, so a database with live data is
brought up to date by applying them — never by deleting and recreating it.

1. **Back up first**, and confirm the backup verified:

   ```powershell
   cd webapp
   python manage.py backup_db
   ```

2. Pull the new version:

   ```powershell
   git pull
   ```

3. Apply any new migrations. This is a no-op when a release changes no models:

   ```powershell
   python manage.py migrate
   ```

4. Rebuild static assets. Needed whenever CSS, JavaScript or templates changed:

   ```powershell
   python manage.py tailwind build
   python manage.py collectstatic --noinput
   ```

5. Restart the server, then hard-refresh the kiosk browser with `Ctrl+F5`. A
   kiosk left open for weeks will otherwise keep serving cached JavaScript.

If an update goes wrong, restore the backup taken in step 1 and check out the
previous commit. The database is a single file, which makes rollback quick.

### Upgrading an installation set up before migrations were tracked

Early versions of this repository ignored `webapp/*/migrations`, so installations
from that era generated their own untracked migration files. `git pull` refuses to
overwrite them. Once per machine:

```powershell
cd webapp
python manage.py backup_db
Remove-Item -Recurse -Force kiosk\migrations
git pull
python manage.py migrate kiosk --fake-initial
```

`--fake-initial` records the initial migration as applied without re-creating
tables that already exist; it issues no schema changes and touches no data.

Before relying on it, confirm the existing database actually matches the current
models — `--fake-initial` will mark things applied even if a column is missing:

```powershell
python manage.py shell -c "from django.db import connection; from django.apps import apps; c=connection.cursor(); [print(m._meta.db_table, 'OK' if not ({f.column for f in m._meta.local_fields} - {r[1] for r in (c.execute('PRAGMA table_info(%s)' % m._meta.db_table), c.fetchall())[1]}) else 'MISMATCH') for m in apps.get_app_config('kiosk').get_models()]"
```

Every table should report `OK`. If one reports `MISMATCH`, that installation's
schema is behind its code — reconcile it before faking anything.

## Development

After changing a model, generate the migration and commit it alongside the model
change, so every installation builds the same schema:

```powershell
python manage.py makemigrations
python manage.py migrate
```

To check whether models and migrations have drifted apart:

```powershell
python manage.py makemigrations --check --dry-run
```

## Notes

- The checkout button is disabled until a card has been scanned.
- Set `DEBUG = False` and configure `ALLOWED_HOSTS` before production deployment.
- The secret key in `settings.py` should be moved to an environment variable before production.
- Database file is `webapp/db.sqlite3`. It is not in version control — back it up (see [Backups](#backups)).
- Backups are written to `webapp/backups/` and are not in version control either.

## Key Files

- `kiosk/models.py` — Product, Card, Cart, CartItem, Payment models
- `kiosk/views.py` — API endpoints and backend logic
- `kiosk/admin.py` — admin configuration, billing export, daily sales view
- `kiosk/templates/kiosk/index.html` — main kiosk UI
- `kiosk/static/kiosk/baronpay.js` — cart logic, card input, checkout flow
- `kiosk/management/commands/backup_db.py` — verified database snapshots
