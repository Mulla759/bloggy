# Bloggy

Minimal blog-style web app with session auth, SQLite, and optional media uploads.

## Stack

- Backend: Flask (Python)
- Database: SQLite
- Frontend: server-rendered HTML + lightweight CSS
- Auth: username/password with hashed passwords

## Project Structure

- `app/` main backend code
- `templates/` HTML templates
- `static/` CSS
- `uploads/` local media files
- `db/` SQLite database
- `api/` Vercel serverless entrypoint

## Setup (Local)

1. Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create env file:

```bash
cp .env.example .env
```

4. Set secure values in `.env`:
- `SECRET_KEY`
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD`

5. Initialize DB and create admin user:

```bash
flask --app app.main init-db
flask --app app.main create-admin
```

6. Run:

```bash
flask --app app.main run
```

Open http://127.0.0.1:5000

## Usage

- Public feed: `/`
- Login: `/login`
- Admin posting page: `/admin`

## Deployment

### Option A: Vercel (quick demo)

This repo includes `vercel.json` and `api/index.py` for Vercel deployment.

Important limits on Vercel serverless:
- Local filesystem is ephemeral between deploys/executions.
- SQLite/uploads are not durable for real production blogging.

Use this mainly for testing/demo.

### Option B: Basic VPS (recommended for persistence)

On a small VPS, this app can run with very low resource usage.

Quick approach:
1. Clone repo on server (private repo recommended).
2. Create `.env` with secure values.
3. Install Python and deps.
4. Run with Gunicorn:

```bash
pip install gunicorn

gunicorn -w 2 -b 0.0.0.0:8000 app.main:app
```

5. Put Nginx in front as reverse proxy.
6. Keep `db/` and `uploads/` on persistent disk.

## Security Notes

- No secrets are hardcoded in templates or frontend.
- Passwords are hashed using Werkzeug secure hash functions.
- Keep `.env` private and never commit it.
- Keep repo private if you do not want source publicly visible.

## About Hiding Media and Client Exposure

Any media shown in a browser can be fetched by the browser. It cannot be fully hidden if displayed.

What this app does:
- Stores media server-side (`uploads/`)
- Serves media via backend route (`/uploads/<filename>`)
- Avoids hardcoded external media URLs

If you need stricter protection later, add signed URLs, access controls, or watermarking.
