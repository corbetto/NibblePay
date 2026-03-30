# CleanPay

![Version](https://img.shields.io/badge/version-1.5.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)
![Django](https://img.shields.io/badge/django-5.x-green.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

A self-service point-of-sale kiosk web application built with Django. Designed for touchless checkout using RFID card readers configured as USB HID devices. Data is stored locally in SQLite with admin access via Django admin.

## Dependencies

- Python 3.8+
- Django 5.2+
- django-tailwind
- (Optional) Pillow if you add image upload features

Install dependencies:

```bash
pip install -r requirements.txt
```

## Setup and Run

1. Clone repository and enter project:

```bash
git clone <repo_url>
cd BaronPay-main
```

2. Create and activate virtual environment:

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Enter Django folder:

```bash
cd webapp
```

5. Apply migrations:

```bash
python manage.py migrate
```

If this is the first time after the model change, run:

```bash
python manage.py makemigrations kiosk
python manage.py migrate
```

6. Create superuser:

```bash
python manage.py createsuperuser
```

7. Build Tailwind assets (when updating UI classes):

```bash
python manage.py tailwind build
python manage.py collectstatic --noinput
```

8. Start development server:

```bash
python manage.py runserver
```

9. Open in browser:

- Kiosk: `http://127.0.0.1:8000/`
- Admin: `http://127.0.0.1:8000/admin/`

## Optional Demo Data

```bash
python manage.py populate_products
python manage.py populate_sales_data
```

## Data Export

### Via Kiosk UI (One-Click Export)
- Click the export button on the kiosk page
- **Important**: This exports only *completed* transactions and **deletes them from the database**
- CSV includes: `Transaction ID`, `Card Number`, `User`, `Product Name`, `Price`, `Date Created`, `Date Completed`

### Via Admin Panel
Navigate to `http://127.0.0.1:8000/admin/` and go to **Transactions**:

1. **Export Selected**: Select specific carts and choose "Export selected transactions to CSV"
2. **Export Full Database**: Choose "Export entire database to CSV" (exports all transactions regardless of status, does **not** delete)

Both generate CSV files with complete transaction history linked to Users.

## Useful Notes

- Checkout button remains disabled until a card scans and attaches to cart.
- The cart can optionally be linked to a Django user via `user_id` in the API payload. All exports include user information.
- Set `DEBUG = False` and configure `ALLOWED_HOSTS` before production deployment.
- Database file is `webapp/db.sqlite3`.

## Key Files

- `kiosk/templates/kiosk/index.html` - main kiosk UI
- `kiosk/static/kiosk/baronpay.js` - cart logic + card input + checkout flow
- `kiosk/views.py` - API endpoints and backend logic
- `kiosk/models.py` - products, card, cart, cart item models
