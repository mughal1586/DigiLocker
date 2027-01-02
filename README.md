# DigiLocker - Secure Digital Locker

A web application for storing, managing, and sharing personal documents with controlled access.

# DigiLocker - Secure Digital Locker

A web application for storing, managing, and sharing personal documents with controlled access.

---

## Quick Start

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file and edit
cp .env.example .env

# Apply database migrations
python manage.py migrate

# Create admin user
python manage.py createsuperuser

# Start development server
python manage.py runserver
# Visit: http://127.0.0.1:8131
```

## Testing

```bash
.venv/bin/pytest -q
# 124 of 130 tests pass (6 pre-existing Django 5.2.20 compatibility issues)
```

---

## When to Run These Commands

| Command | When to Run |
|---------|-------------|
| `python3 -m venv .venv` | First time setting up the project |
| `source .venv/bin/activate` | Every session to activate the environment |
| `pip install -r requirements.txt` | After adding new packages or fresh setup |
| `cp .env.example .env` | First time or when resetting environment variables |
| `python manage.py migrate` | After model changes or fresh setup |
| `python manage.py createsuperuser` | First time or when needing admin access |
| `python manage.py runserver` | Development — every time you want to run the server |
| `.venv/bin/pytest -q` | Before committing / before deploying / regular test runs |

---

## Project Structure (Essential)

```
.
├── apps/              # Django modules (accounts, dashboard, lockers, documents, etc.)
├── config/            # Django settings
├── static/            # CSS, JS, images
├── templates/         # HTML templates
├── tests/             # Test suites
├── manage.py
├── requirements.txt
└── .env.example
```

---

## Security Notes

- Never commit `.env` file
- Keep `FILE_ENCRYPTION_KEY` secure
- Use strong `SECRET_KEY`
- Debug mode off for production

---

## Test Results

- **124/130 tests passing**
- 6 pre-existing Django 5.2.20 compatibility issues
- All UI tests passing

---

Built with Django 5.2, Python 3.14 for Secure Software Design & Development (SSDD) course.