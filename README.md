# CleanPay

![Version](https://img.shields.io/badge/version-1.5.0-blue.svg)
![Python](https://img.shields.io/badge/python-3.8%2B-blue.svg)
![Django](https://img.shields.io/badge/django-5.x-green.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

A self-service point of sale kiosk web application built with Django. Designed for touchless checkout using RFID card readers that function as USB HID devices. The system uses a hidden text input field to capture card scans, enabling quick product selection and payment processing without physical interaction. Cart items preserve historical pricing, and all transactions are tracked through the Django admin interface.

![Example](baronpay_example.png)

## Dependencies

- Python 3.8+
- Django 5.2+
- django-tailwind (for local Tailwind compilation)
- Pillow (if image handling is needed)

Install via:

```bash
pip install -r requirements.txt
```

## Setup and Run

1. Clone the repo
   ```bash
git clone <repo_url> && cd BaronPay-main
   ```

2. Create and activate a virtual env

   - macOS/Linux:
     ```bash
python -m venv .venv
source .venv/bin/activate
     ```

   - Windows (PowerShell):
     ```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
     ```

3. Install dependencies
   ```bash
pip install -r requirements.txt
   ```

4. Enter Django folder
   ```bash
cd webapp
   ```

5. Apply migrations
   ```bash
python manage.py migrate
   ```

6. Create an admin user
   ```bash
python manage.py createsuperuser
   ```

7. Build Tailwind assets (if you changed templates or classes)
   ```bash
python manage.py tailwind build
python manage.py collectstatic --noinput
   ```

8. Start server
   ```bash
python manage.py runserver
   ```

9. Open UI
   - Kiosk: `http://127.0.0.1:8000/`
   - Admin: `http://127.0.0.1:8000/admin/`

## Optional seed data (helpful for local testing)

```bash
python manage.py populate_products
python manage.py populate_sales_data
```

## Notes

- If the checkout button is gray, scan a card first, then it becomes active.
- For production, set `DEBUG = False` and configure `ALLOWED_HOSTS`.
- The app stores records in local SQLite (`db.sqlite3`).

## Open pickle points

- `kiosk/templates/kiosk/index.html` - UI layout and Tailwind styling
- `kiosk/static/kiosk/baronpay.js` - card scanning behavior + checkout logic
- `kiosk/views.py` - backend endpoints (`finish_cart`, `checkout`, `export_data`)
