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

## Admin Panel

Access the admin panel at `http://127.0.0.1:8000/admin/`.

### Billing Export
Go to **Cards**, select the cards to bill, and choose **"Export balances for billing"** from the Actions dropdown. Downloads a CSV with each card's number, alias, and current balance. Each exported card is stamped with today's date as `last_billed_date`.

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

## Notes

- The checkout button is disabled until a card has been scanned.
- Set `DEBUG = False` and configure `ALLOWED_HOSTS` before production deployment.
- The secret key in `settings.py` should be moved to an environment variable before production.
- Database file is `webapp/db.sqlite3`.

## Key Files

- `kiosk/models.py` — Product, Card, Cart, CartItem, Payment models
- `kiosk/views.py` — API endpoints and backend logic
- `kiosk/admin.py` — admin configuration, billing export, daily sales view
- `kiosk/templates/kiosk/index.html` — main kiosk UI
- `kiosk/static/kiosk/baronpay.js` — cart logic, card input, checkout flow
