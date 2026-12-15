# 🤖 Alphsto Bot Builder

Telegram Bot that creates and packages other Telegram bots (`main.py`, `requirements.txt`, `Dockerfile`, `docker-compose.yml`, `Procfile`, `render.yaml`, `.env`, `README.md`) as a ready-to-deploy `.zip` archive.

## Features
- **Time-Based Plan Validity:** Grant 7d / 30d / 90d / Lifetime plans, `/myplan`, `/addplan`, `/revoke`, `/users`, and 1-click Admin approval buttons.
- **3 Frameworks:** TeleBot (`fasttelebot`), Pyrogram (`fast_pyrogram`), Aiogram 3 (`fast_aiogram`).
- **Hosting Modes:** Background Worker or Web Service + Keep-Alive (`$PORT` `/health` server for Render/Heroku/Koyeb).
- **Toggleable Modules:** Inline keyboards, reply menus, user roles, protected content, channel post copier, admin forward, auto-delete, force-join guard, broadcast, ban system, stats, MongoDB (`fastmon`), PDF Tools (`fastpdf`), and Channel PDF Vault & Search.
- **Custom Command Builder:** Add custom `/commands` with role restrictions (`Everyone` / `Auth` / `Admin only`) and optional automatic forward-to-admin.

## Run Locally
```bash
pip install -r requirements.txt
cp .env.example .env  # Fill BOT_TOKEN and ADMIN_IDS
python main.py
```

## Deploy with Docker
```bash
docker build -t bot-builder .
docker run -d --env-file .env bot-builder
```
