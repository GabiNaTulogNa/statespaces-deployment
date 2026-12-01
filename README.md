# StateSpaces Prototype

Quick Django prototype for StateSpaces

## Setup

```bash
git clone https://github.com/yw-blp/statespaces-prototype.git
cd statespaces-prototype
```

# Virtual Environment

```bash
python -m venv .venv
.venv\Scripts\activate        # For Windows
source .venv/bin/activate     # For macOS/Linux
```

# Install Dependencies

```bash
pip install -r requirements.txt
```

## Setup .env File

The .env file requires several fields. 
For DATABASE_URL, use own database URL or inquire group for url.

```bash
SECRET_KEY=any-long-random-string
DEBUG=True
DATABASE_URL=postgresql://USER:PASSWORD@HOST/neondb?sslmode=require
```
## Migrate and Populate

If using a different database, migrate the models
Then use seed_data to populate

```bash
python manage.py migrate
python manage.py seed_data
```

# Run

```bash
python manage.py runserver
```

Then open http://127.0.0.1:8000 (or http://127.0.0.1:8000/admin for admin page)

## Structure

- config/ contains the project settings and the root URL config
- statespaces/ is the main app (models, views, templates)
