# Bloggy — Setup Instructions for Your Own Instance

This guide walks you through setting up **Bloggy**, a minimal personal blog app, on your own machine or server.

## What You Get

- **Personal blog**: Post content with optional images/videos
- **Admin login**: Secure username/password authentication
- **No complexity**: SQLite database, Flask backend, server-rendered HTML
- **Low resource usage**: Runs efficiently on tiny servers

## Prerequisites

- Python 3.8+
- Git
- ~50MB disk space (+ uploads folder for media)

## Local Setup (macOS/Linux)

### 1. Clone the Repository

```bash
git clone https://github.com/Mulla759/bloggy.git
cd bloggy
```

### 2. Create Virtual Environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On Windows:
```bash
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Create `.env` File

Copy the example and fill in your own values:

```bash
cp .env.example .env
```

Edit `.env`:
```env
SECRET_KEY=pick-a-long-random-string-here
DATABASE_PATH=./db/bloggy.sqlite3
UPLOAD_FOLDER=./uploads
MAX_CONTENT_MB=20
ALLOWED_EXTENSIONS=png,jpg,jpeg,gif,webp,mp4,webm,mov
ADMIN_USERNAME=your-username
ADMIN_PASSWORD=your-secure-password
```

**Important**: Never commit `.env` to git. It's already in `.gitignore`.

### 5. Initialize Database & Create Admin User

```bash
flask --app app.main init-db
flask --app app.main create-admin
```

You should see:
```
Database initialized.
Admin user created.
```

### 6. Run Locally

```bash
flask --app app.main run
```

Open **http://127.0.0.1:5000** in your browser.

**Login**: Use the `ADMIN_USERNAME` and `ADMIN_PASSWORD` from `.env`

## Usage

### Public Feed
- **` /` (homepage)**: Everyone sees posts in reverse chronological order

### Admin Area
- **`/login`**: Sign in with your credentials
- **`/admin`**: Create new posts
  - Title (optional)
  - Content (required, supports plain text + newlines)
  - Media file (optional: image or video)

## Server Deployment

### Option A: Simple VPS (Recommended for Durability)

Use this approach for a blog that persists and stays online.

**Setup on DigitalOcean, Linode, AWS EC2, or any Linux VPS:**

1. **SSH into your server**:
   ```bash
   ssh root@your-server-ip
   ```

2. **Install Python & Git**:
   ```bash
   apt update && apt install -y python3 python3-pip python3-venv git
   ```

3. **Clone and setup**:
   ```bash
   git clone https://github.com/YOUR-USERNAME/bloggy.git
   cd bloggy
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Create `.env`** with production values (keep SECRET_KEY and password secure)

5. **Initialize DB and admin**:
   ```bash
   flask --app app.main init-db
   flask --app app.main create-admin
   ```

6. **Use Gunicorn** (production WSGI server):
   ```bash
   pip install gunicorn
   gunicorn -w 2 -b 0.0.0.0:8000 app.main:app
   ```

7. **Setup Nginx reverse proxy** (optional but recommended):
   ```bash
   apt install -y nginx
   ```

   Create `/etc/nginx/sites-available/bloggy`:
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;

       location / {
           proxy_pass http://127.0.0.1:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }

       location /uploads {
           alias /path/to/bloggy/uploads;
       }
   }
   ```

   Enable and restart:
   ```bash
   ln -s /etc/nginx/sites-available/bloggy /etc/nginx/sites-enabled/
   systemctl restart nginx
   ```

8. **Keep app running with systemd**:

   Create `/etc/systemd/system/bloggy.service`:
   ```ini
   [Unit]
   Description=Bloggy Flask App
   After=network.target

   [Service]
   User=www-data
   WorkingDirectory=/path/to/bloggy
   Environment="PATH=/path/to/bloggy/.venv/bin"
   ExecStart=/path/to/bloggy/.venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 app.main:app
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

   Enable and start:
   ```bash
   systemctl enable bloggy
   systemctl start bloggy
   ```

9. **Add SSL (Let's Encrypt)**:
   ```bash
   apt install -y certbot python3-certbot-nginx
   certbot --nginx -d your-domain.com
   ```

### Option B: Vercel (Quick Demo, Ephemeral)

**Note**: Vercel's serverless platform has ephemeral storage. Uploads and the database won't persist between deploys. Good for testing only.

1. Fork this repo on GitHub
2. Connect to Vercel: https://vercel.com/import
3. Deploy (Vercel auto-detects `vercel.json`)
4. Each deploy resets the database/uploads

**Not recommended for a real blog**—use Option A (VPS) instead.

## Troubleshooting

### "ModuleNotFoundError: No module named 'flask'"
- Make sure you activated the virtual environment: `source .venv/bin/activate`

### "Database locked" error
- SQLite is fine for personal blogs, but if you hit this often, consider PostgreSQL on a VPS

### Uploads not showing
- Check `UPLOAD_FOLDER` path in `.env` is correct
- Ensure Nginx/server has read permissions on the folder
- Verify file size is under `MAX_CONTENT_MB`

### App crashes after deploy
- Check `.env` is created and SECRET_KEY is set
- Review Gunicorn/systemd logs: `journalctl -u bloggy`

## Tips & Best Practices

1. **Keep `.env` private**: Never commit it. Store it securely on your server.
2. **Backup your database**: Regularly copy `db/bloggy.sqlite3`
3. **Secure your admin password**: Use a strong, unique password
4. **Monitor disk usage**: `uploads/` folder can grow; clean up old media files periodically
5. **Use a custom domain**: Point a domain to your server for a personal touch

## Future Enhancements

Some ideas you could add later:
- Comments on posts
- Draft posts (save without publishing)
- Post editing/deletion
- Markdown support
- Custom themes

But start simple—ship something now, iterate later.

## Questions?

Check [README.md](README.md) for architecture details.

Happy blogging! 🚀
