"""
bot_builder.generator - Generates complete, runnable Telegram Bot projects
(main.py, requirements.txt, Dockerfile, docker-compose.yml, Procfile, render.yaml,
runtime.txt, .env, README.md) and packages them into an in-memory .zip archive.
"""
import io
import re
import zipfile
from typing import Dict, Any, List

GITHUB_USER = "lelobhai2456"

FRAMEWORKS = {
    "telebot": {
        "title": "TeleBot (fasttg - Sync)",
        "desc": (
            "• Synchronous, beginner-friendly &amp; ultra-fast setup\n"
            "• Built-in step-by-step form wizard (<code>bot.ask</code>)\n"
            "• 1-line keyboards (<code>ikb</code>, <code>menu</code>), roles &amp; protected content"
        ),
        "repo": f"git+https://github.com/{GITHUB_USER}/fasttelebot.git",
    },
    "pyrogram": {
        "title": "Pyrogram (fast_pyrogram - MTProto)",
        "desc": (
            "• Asynchronous MTProto engine (supports up to 2GB files)\n"
            "• Great for media bots, forwarders &amp; high-speed bots\n"
            "• 1-line keyboards (<code>ikb</code>, <code>menu</code>), roles &amp; protected content"
        ),
        "repo": f"git+https://github.com/{GITHUB_USER}/fast_pyrogram.git",
    },
    "aiogram": {
        "title": "Aiogram 3 (fast_aiogram - Async)",
        "desc": (
            "• Modern async architecture for high-traffic bots\n"
            "• Non-blocking performance with zero asyncio boilerplate\n"
            "• 1-line keyboards (<code>ikb</code>, <code>menu</code>), roles &amp; protected content"
        ),
        "repo": f"git+https://github.com/{GITHUB_USER}/fast_aiogram.git",
    },
}

DEPLOY_MODES = {
    "worker": {
        "title": "⚙️ Background Worker (Polling)",
        "desc": "Runs as a background worker (Heroku/Render Worker, VPS, Docker).",
    },
    "web": {
        "title": "🌐 Web Service + Keep-Alive Server",
        "desc": "Binds to $PORT with a /health HTTP server (Render Free Web, Heroku Web, Koyeb, Railway).",
    },
}

FEATURES = {
    "ikb": "🔘 Inline Keyboards & Redirects",
    "menu": "📱 Reply Menu Buttons",
    "roles": "👥 User Roles (Admin / Auth / Guest)",
    "protect": "🛡️ Protected Content (No Screenshot/Fwd)",
    "channel": "📢 Channel Post Copier (No Watermark)",
    "admin_fwd": "📩 Support / Forward to Admin",
    "temp_msg": "⏳ Auto-Delete Messages",
    "force_join": "🚧 Force Join Channel Guard",
    "broadcast": "📣 Admin Broadcast (/broadcast)",
    "ban_sys": "🚫 Ban / Unban Users (/ban, /unban)",
    "stats": "📊 Bot Stats & Uptime (/stats)",
    "mongo": "🍃 MongoDB Database (fastmon)",
}


def sanitize_name(name: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]", "_", name.strip())
    return cleaned or "my_telegram_bot"


def _build_env(cfg: Dict[str, Any]) -> str:
    feats = set(cfg.get("features", []))
    lines = [
        f"BOT_TOKEN={cfg.get('bot_token') or 'YOUR_BOT_TOKEN_HERE'}",
        f"ADMIN_IDS={cfg.get('admin_ids') or '123456789'}",
    ]
    if cfg.get("framework") == "pyrogram":
        lines.append(f"API_ID={cfg.get('api_id') or '1234567'}")
        lines.append(f"API_HASH={cfg.get('api_hash') or 'YOUR_API_HASH_HERE'}")
    if "mongo" in feats:
        lines.append(f"MONGO_URI={cfg.get('mongo_uri') or 'mongodb://localhost:27017'}")
    if "force_join" in feats:
        lines.append(f"FORCE_CHANNEL={cfg.get('force_channel') or '@your_channel'}")
    if cfg.get("deploy_mode") == "web":
        lines.append("PORT=8080")
    return "\n".join(lines) + "\n"


def _build_requirements(cfg: Dict[str, Any]) -> str:
    fw = cfg.get("framework", "telebot")
    reqs = [
        FRAMEWORKS[fw]["repo"],
        "python-dotenv>=1.0.0",
    ]
    if "mongo" in cfg.get("features", []):
        reqs.append(f"git+https://github.com/{GITHUB_USER}/fastmon.git")
    return "\n".join(reqs) + "\n"


def _build_dockerfile(cfg: Dict[str, Any]) -> str:
    port_line = "EXPOSE 8080\n\n" if cfg.get("deploy_mode") == "web" else ""
    return (
        "FROM python:3.12-slim\n\n"
        "WORKDIR /app\n\n"
        "# git is required to install fast* packages from GitHub\n"
        "RUN apt-get update && apt-get install -y --no-install-recommends git \\\n"
        "    && rm -rf /var/lib/apt/lists/*\n\n"
        "COPY requirements.txt .\n"
        "RUN pip install --no-cache-dir -r requirements.txt\n\n"
        "COPY . .\n\n"
        f"{port_line}"
        'CMD ["python", "main.py"]\n'
    )


def _build_procfile(cfg: Dict[str, Any]) -> str:
    if cfg.get("deploy_mode") == "web":
        return "web: python main.py\n"
    return "worker: python main.py\n"


def _build_runtime() -> str:
    return "python-3.12.7\n"


def _build_render_yaml(cfg: Dict[str, Any]) -> str:
    name = sanitize_name(cfg.get("bot_name", "my_telegram_bot")).lower().replace("_", "-")
    service_type = "web" if cfg.get("deploy_mode") == "web" else "worker"
    feats = set(cfg.get("features", []))

    env_vars = [
        "      - key: BOT_TOKEN\n        sync: false",
        "      - key: ADMIN_IDS\n        sync: false",
    ]
    if cfg.get("framework") == "pyrogram":
        env_vars.append("      - key: API_ID\n        sync: false")
        env_vars.append("      - key: API_HASH\n        sync: false")
    if "mongo" in feats:
        env_vars.append("      - key: MONGO_URI\n        sync: false")
    if "force_join" in feats:
        env_vars.append("      - key: FORCE_CHANNEL\n        sync: false")

    health = "    healthCheckPath: /health\n" if service_type == "web" else ""

    return (
        "services:\n"
        f"  - type: {service_type}\n"
        f"    name: {name}\n"
        "    env: python\n"
        "    plan: free\n"
        "    buildCommand: pip install -r requirements.txt\n"
        "    startCommand: python main.py\n"
        f"{health}"
        "    envVars:\n"
        + "\n".join(env_vars)
        + "\n"
    )


def _build_compose(cfg: Dict[str, Any]) -> str:
    has_mongo = "mongo" in cfg.get("features", [])
    is_web = cfg.get("deploy_mode") == "web"
    compose = (
        "services:\n"
        "  bot:\n"
        "    build: .\n"
        "    restart: unless-stopped\n"
        "    env_file:\n"
        "      - .env\n"
    )
    if is_web:
        compose += "    ports:\n      - \"8080:8080\"\n"
    if has_mongo:
        compose += (
            "    depends_on:\n"
            "      - mongo\n\n"
            "  mongo:\n"
            "    image: mongo:7\n"
            "    restart: unless-stopped\n"
            "    volumes:\n"
            "      - mongo_data:/data/db\n\n"
            "volumes:\n"
            "  mongo_data:\n"
        )
    return compose


def _build_readme(cfg: Dict[str, Any]) -> str:
    name = sanitize_name(cfg.get("bot_name", "my_telegram_bot"))
    fw_title = FRAMEWORKS[cfg.get("framework", "telebot")]["title"]
    deploy_title = DEPLOY_MODES[cfg.get("deploy_mode", "worker")]["title"]
    feats = [FEATURES[f] for f in cfg.get("features", []) if f in FEATURES]
    feat_list = "\n".join(f"- {f}" for f in feats) or "- Basic /start command"

    return (
        f"# {name}\n\n"
        f"Generated with **Bot Builder** using **{fw_title}**.\n"
        f"**Deployment Mode:** {deploy_title}\n\n"
        f"## Included Features\n{feat_list}\n\n"
        f"## Quick Start (Local)\n"
        f"```bash\n"
        f"pip install -r requirements.txt\n"
        f"python main.py\n"
        f"```\n\n"
        f"## Deploy to Render\n"
        f"Push this folder to GitHub and create a Blueprint from `render.yaml`.\n\n"
        f"## Deploy to Heroku\n"
        f"Includes `Procfile` and `runtime.txt` ready for `git push heroku main`.\n\n"
        f"## Deploy with Docker\n"
        f"```bash\n"
        f"docker compose up -d --build\n"
        f"```\n"
    )


def _keepalive_snippet() -> List[str]:
    return [
        "import threading",
        "from http.server import BaseHTTPRequestHandler, HTTPServer",
        "",
        "def start_web_server():",
        '    port = int(os.getenv("PORT", "8080"))',
        "    class _HealthHandler(BaseHTTPRequestHandler):",
        "        def do_GET(self):",
        "            self.send_response(200)",
        '            self.send_header("Content-type", "text/plain")',
        "            self.end_headers()",
        '            self.wfile.write(b"Bot is running!")',
        "        def log_message(self, format, *args):",
        "            pass",
        '    server = HTTPServer(("0.0.0.0", port), _HealthHandler)',
        "    threading.Thread(target=server.serve_forever, daemon=True).start()",
        "",
    ]


def _build_telebot_main(cfg: Dict[str, Any]) -> str:
    feats = set(cfg.get("features", []))
    custom_cmds: List[Dict[str, Any]] = cfg.get("custom_cmds", [])
    name = cfg.get("bot_name", "My Bot")
    is_web = cfg.get("deploy_mode") == "web"

    imports = ["import os", "import time", "from dotenv import load_dotenv", "from fasttg import FastBot, ikb, menu"]
    if "mongo" in feats:
        imports.append("from fastmon import FastMon")

    lines = [
        f'"""\n{name} - Built with fasttg (TeleBot)\n"""',
        *imports,
        "",
        "load_dotenv()",
        'BOT_TOKEN = os.getenv("BOT_TOKEN")',
        'ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]',
        "START_TIME = time.time()",
        "",
        "bot = FastBot(token=BOT_TOKEN, admin_ids=ADMIN_IDS)",
    ]

    if "mongo" in feats:
        lines += [
            f'db = FastMon(os.getenv("MONGO_URI", "mongodb://localhost:27017"), db_name="{sanitize_name(name)}")',
        ]
    else:
        lines += ["KNOWN_USERS = set()"]

    if "ban_sys" in feats and "mongo" not in feats:
        lines += ["BANNED_USERS = set()"]

    if "force_join" in feats:
        lines += ['FORCE_CHANNEL = os.getenv("FORCE_CHANNEL", "@your_channel")']

    if is_web:
        lines += [""] + _keepalive_snippet()

    lines += [
        "",
        '@bot.cmd("start", doc="Start the bot")',
        "def on_start(msg):",
        "    uid = msg.from_user.id",
    ]

    if "ban_sys" in feats:
        if "mongo" in feats:
            lines += ["    if db.user.is_banned(uid):", '        bot.send_message(msg.chat.id, "🚫 You are banned.")', "        return"]
        else:
            lines += ["    if uid in BANNED_USERS:", '        bot.send_message(msg.chat.id, "🚫 You are banned.")', "        return"]

    if "mongo" in feats:
        lines += [
            '    db.user.add(uid, name=msg.from_user.first_name, username=msg.from_user.username or "", role=bot.role(uid))',
        ]
    else:
        lines += ["    KNOWN_USERS.add(uid)"]

    if "force_join" in feats:
        lines += [
            '    if FORCE_CHANNEL and not bot.is_admin(uid):',
            '        if not bot.check_force_join(msg, FORCE_CHANNEL, f"https://t.me/{FORCE_CHANNEL.lstrip(\'@\')}", FORCE_CHANNEL):',
            "            return",
        ]

    if "menu" in feats:
        btn_rows = []
        if "protect" in feats:
            btn_rows.append('"🔒 Protected"')
        if "temp_msg" in feats:
            btn_rows.append('"⏳ Temp Msg"')
        if "admin_fwd" in feats:
            btn_rows.append('"📩 Contact Admin"')
        if not btn_rows:
            btn_rows.append('"ℹ️ Info"')
        lines += [
            f"    kb = menu([[{', '.join(btn_rows)}]])",
            f'    bot.send_message(msg.chat.id, "👋 Welcome to <b>{name}</b>!", reply_markup=kb)',
        ]
    else:
        lines += [f'    bot.send_message(msg.chat.id, "👋 Welcome to <b>{name}</b>!")']

    if "ikb" in feats:
        lines += [
            "",
            '@bot.cmd("links", doc="Open inline links")',
            "def on_links(msg):",
            "    kb = ikb([",
            '        [("👍 Like", "like_btn"), ("🌐 Website", "https://telegram.org")]',
            "    ])",
            '    bot.send_message(msg.chat.id, "Choose an option:", reply_markup=kb)',
            "",
            '@bot.click("like_btn")',
            "def on_like(call):",
            '    bot.answer_callback_query(call.id, "Thanks for liking! ❤️", show_alert=True)',
        ]

    if "roles" in feats:
        lines += [
            "",
            '@bot.cmd("admin", doc="Admin panel")',
            '@bot.admin(error="⛔ Admins only.")',
            "def on_admin(msg):",
            '    bot.reply_to(msg, f"👑 Admin Panel | Authorized users: {len(bot.auth_ids)}")',
            "",
            '@bot.cmd("auth_user", doc="Authorize a user ID (Admin)")',
            "@bot.admin()",
            "def on_auth_user(msg):",
            "    parts = msg.text.split()",
            "    if len(parts) < 2:",
            '        bot.reply_to(msg, "Usage: /auth_user <user_id>")',
            "        return",
            "    bot.add_auth(int(parts[1]))",
            '    bot.reply_to(msg, f"✅ Authorized user {parts[1]}")',
        ]

    if "protect" in feats:
        lines += [
            "",
            '@bot.text("🔒 Protected")',
            '@bot.cmd("secret", doc="Get protected content")',
        ]
        if "roles" in feats:
            lines.append('@bot.auth(error="🔒 Authorized users only!")')
        lines += [
            "def on_secret(msg):",
            '    bot.send_safe(msg.chat.id, "🛡️ This message is protected. Screenshots & forwards are disabled.")',
        ]

    if "channel" in feats:
        lines += [
            "",
            '@bot.cmd("copypost", doc="Copy post between channels (Admin)")',
            "@bot.admin()",
            "def on_copy_post(msg):",
            "    parts = msg.text.split()",
            "    if len(parts) < 4:",
            '        bot.reply_to(msg, "Usage: /copypost <from_chat> <to_chat> <msg_id>")',
            "        return",
            "    bot.copy_post(parts[1], parts[2], int(parts[3]), protect=True)",
            '    bot.reply_to(msg, "✅ Post copied cleanly!")',
        ]

    if "admin_fwd" in feats:
        lines += [
            "",
            '@bot.text("📩 Contact Admin")',
            '@bot.cmd("support", doc="Send message to admin")',
            "def on_support(msg):",
            '    sent = bot.send_message(msg.chat.id, "📝 Send your message for the admin (or /cancel):")',
            "    def _fwd(u_msg, ctx):",
            '        bot.to_admin(u_msg, note="Support message")',
            '        bot.send_message(u_msg.chat.id, "✅ Forwarded to admin!")',
            "    bot.ask(sent, [_fwd])",
        ]

    if "temp_msg" in feats:
        lines += [
            "",
            '@bot.text("⏳ Temp Msg")',
            '@bot.cmd("temp", doc="Self-destructing message")',
            "def on_temp(msg):",
            '    bot.send_temp(msg.chat.id, "💣 This message will self-destruct in 5 seconds!", sec=5)',
        ]

    if "broadcast" in feats:
        uids_expr = "db.user.all_ids()" if "mongo" in feats else "list(KNOWN_USERS)"
        lines += [
            "",
            '@bot.cmd("broadcast", doc="Broadcast message to all users (Admin)")',
            "@bot.admin()",
            "def on_broadcast(msg):",
            '    text = msg.text.partition(" ")[2].strip()',
            "    if not text:",
            '        bot.reply_to(msg, "Usage: /broadcast <message>")',
            "        return",
            f"    stats = bot.broadcast({uids_expr}, text)",
            '    bot.reply_to(msg, f"📣 Sent: {stats[\'success\']} | Blocked: {stats[\'blocked\']}")',
        ]

    if "ban_sys" in feats:
        lines += [
            "",
            '@bot.cmd("ban", doc="Ban a user ID (Admin)")',
            "@bot.admin()",
            "def on_ban(msg):",
            "    parts = msg.text.split()",
            "    if len(parts) < 2:",
            '        bot.reply_to(msg, "Usage: /ban <user_id>")',
            "        return",
            "    uid = int(parts[1])",
            "    db.user.ban(uid)" if "mongo" in feats else "    BANNED_USERS.add(uid)",
            '    bot.reply_to(msg, f"🚫 Banned user {uid}")',
            "",
            '@bot.cmd("unban", doc="Unban a user ID (Admin)")',
            "@bot.admin()",
            "def on_unban(msg):",
            "    parts = msg.text.split()",
            "    if len(parts) < 2:",
            '        bot.reply_to(msg, "Usage: /unban <user_id>")',
            "        return",
            "    uid = int(parts[1])",
            "    db.user.unban(uid)" if "mongo" in feats else "    BANNED_USERS.discard(uid)",
            '    bot.reply_to(msg, f"✅ Unbanned user {uid}")',
        ]

    if "stats" in feats:
        count_expr = "db.user.count()" if "mongo" in feats else "len(KNOWN_USERS)"
        lines += [
            "",
            '@bot.cmd("stats", doc="Bot statistics (Admin)")',
            "@bot.admin()",
            "def on_stats(msg):",
            "    up = int(time.time() - START_TIME)",
            f'    bot.reply_to(msg, f"📊 <b>Bot Stats</b>\\n• Users: {{{count_expr}}}\\n• Uptime: {{up}}s")',
        ]

    for c in custom_cmds:
        cname = c["cmd"].lstrip("/")
        creply = c["reply"].replace('"', '\\"')
        role = c.get("role", "all")
        fwd = c.get("forward_admin", False)
        lines += ["", f'@bot.cmd("{cname}", doc="Custom command")']
        if role == "admin":
            lines.append('@bot.admin(error="⛔ Admin only command.")')
        elif role == "auth":
            lines.append('@bot.auth(error="🔒 Authorized users only.")')
        lines.append(f"def custom_{re.sub(r'[^a-zA-Z0-9_]', '_', cname)}(msg):")
        if fwd:
            lines.append(f'    bot.to_admin(msg, note="User triggered /{cname}")')
        lines.append(f'    bot.send_message(msg.chat.id, "{creply}")')

    lines += [
        "",
        'if __name__ == "__main__":',
        '    print("🚀 Bot is starting...")',
    ]
    if is_web:
        lines.append("    start_web_server()")
    lines += [
        "    try:",
        "        bot.sync_menu()",
        "    except Exception:",
        "        pass",
        "    bot.infinity_polling()",
    ]
    return "\n".join(lines) + "\n"


def _build_async_main(cfg: Dict[str, Any], is_pyro: bool) -> str:
    feats = set(cfg.get("features", []))
    custom_cmds: List[Dict[str, Any]] = cfg.get("custom_cmds", [])
    name = cfg.get("bot_name", "My Bot")
    is_web = cfg.get("deploy_mode") == "web"

    fw_pkg = "fast_pyrogram" if is_pyro else "fast_aiogram"
    fw_cls = "FastPyroBot" if is_pyro else "FastAioBot"
    arg_sig = "client, msg" if is_pyro else "msg"
    call_sig = "client, call" if is_pyro else "call"
    reply_fn = "await msg.reply_text" if is_pyro else "await msg.answer"

    lines = [
        f'"""\n{name} - Built with {fw_pkg}\n"""',
        "import os",
        "import time",
        "from dotenv import load_dotenv",
        f"from {fw_pkg} import {fw_cls}, ikb, menu",
    ]
    if "mongo" in feats:
        lines.append("from fastmon import FastAsyncMon")

    lines += [
        "",
        "load_dotenv()",
        'BOT_TOKEN = os.getenv("BOT_TOKEN")',
        'ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]',
        "START_TIME = time.time()",
    ]

    if is_pyro:
        lines += [
            'API_ID = int(os.getenv("API_ID", "1234567"))',
            'API_HASH = os.getenv("API_HASH", "")',
            "",
            f'bot = {fw_cls}(name="{sanitize_name(name)}", api_id=API_ID, api_hash=API_HASH, bot_token=BOT_TOKEN, admin_ids=ADMIN_IDS)',
        ]
    else:
        lines += ["", f"bot = {fw_cls}(token=BOT_TOKEN, admin_ids=ADMIN_IDS)"]

    if "mongo" in feats:
        lines += [
            f'db = FastAsyncMon(os.getenv("MONGO_URI", "mongodb://localhost:27017"), db_name="{sanitize_name(name)}")',
        ]
    else:
        lines += ["KNOWN_USERS = set()"]

    if "ban_sys" in feats and "mongo" not in feats:
        lines += ["BANNED_USERS = set()"]

    if is_web:
        lines += [""] + _keepalive_snippet()

    lines += [
        "",
        '@bot.cmd("start", doc="Start the bot")',
        f"async def on_start({arg_sig}):",
        "    uid = msg.from_user.id",
    ]

    if "ban_sys" in feats:
        if "mongo" in feats:
            lines += ["    if await db.user.is_banned(uid):", f'        {reply_fn}("🚫 You are banned.")', "        return"]
        else:
            lines += ["    if uid in BANNED_USERS:", f'        {reply_fn}("🚫 You are banned.")', "        return"]

    if "mongo" in feats:
        lines += [
            '    await db.user.add(uid, name=msg.from_user.first_name, username=msg.from_user.username or "", role=bot.role(uid))',
        ]
    else:
        lines += ["    KNOWN_USERS.add(uid)"]

    if "menu" in feats:
        btn_rows = []
        if "protect" in feats:
            btn_rows.append('"🔒 Protected"')
        if "temp_msg" in feats:
            btn_rows.append('"⏳ Temp Msg"')
        if not btn_rows:
            btn_rows.append('"ℹ️ Info"')
        lines += [
            f"    kb = menu([[{', '.join(btn_rows)}]])",
            f'    {reply_fn}("👋 Welcome to <b>{name}</b>!", reply_markup=kb)',
        ]
    else:
        lines += [f'    {reply_fn}("👋 Welcome to <b>{name}</b>!")']

    if "ikb" in feats:
        lines += [
            "",
            '@bot.cmd("links", doc="Open inline links")',
            f"async def on_links({arg_sig}):",
            "    kb = ikb([",
            '        [("👍 Like", "like_btn"), ("🌐 Website", "https://telegram.org")]',
            "    ])",
            f'    {reply_fn}("Choose an option:", reply_markup=kb)',
            "",
            '@bot.click("like_btn")',
            f"async def on_like({call_sig}):",
            '    await call.answer("Thanks for liking! ❤️", show_alert=True)',
        ]

    if "roles" in feats:
        lines += [
            "",
            '@bot.cmd("admin", doc="Admin panel")',
            '@bot.admin(error="⛔ Admins only.")',
            f"async def on_admin({arg_sig}):",
            f'    {reply_fn}(f"👑 Admin Panel | Authorized users: {{len(bot.auth_ids)}}")',
        ]

    if "protect" in feats:
        lines += [
            "",
            '@bot.text("🔒 Protected")',
            '@bot.cmd("secret", doc="Get protected content")',
        ]
        if "roles" in feats:
            lines.append('@bot.auth(error="🔒 Authorized users only!")')
        lines += [
            f"async def on_secret({arg_sig}):",
            '    await bot.send_safe(msg.chat.id, "🛡️ Protected content! Screenshots & forwards are disabled.")',
        ]

    if "channel" in feats:
        lines += [
            "",
            '@bot.cmd("copypost", doc="Copy post between channels (Admin)")',
            "@bot.admin()",
            f"async def on_copy_post({arg_sig}):",
            "    parts = msg.text.split()",
            "    if len(parts) < 4:",
            f'        {reply_fn}("Usage: /copypost <from_chat> <to_chat> <msg_id>")',
            "        return",
            "    await bot.copy_post(parts[1], parts[2], int(parts[3]), protect=True)",
            f'    {reply_fn}("✅ Post copied cleanly!")',
        ]

    if "admin_fwd" in feats:
        lines += [
            "",
            '@bot.cmd("support", doc="Forward message to admin")',
            f"async def on_support({arg_sig}):",
            '    await bot.to_admin(msg, note="Support request")',
            f'    {reply_fn}("✅ Your message was forwarded to the admin!")',
        ]

    if "temp_msg" in feats:
        lines += [
            "",
            '@bot.text("⏳ Temp Msg")',
            '@bot.cmd("temp", doc="Self-destructing message")',
            f"async def on_temp({arg_sig}):",
            '    await bot.send_temp(msg.chat.id, "💣 Self-destructs in 5 seconds!", sec=5)',
        ]

    if "broadcast" in feats:
        uids_expr = "await db.user.all_ids()" if "mongo" in feats else "list(KNOWN_USERS)"
        lines += [
            "",
            '@bot.cmd("broadcast", doc="Broadcast message to all users (Admin)")',
            "@bot.admin()",
            f"async def on_broadcast({arg_sig}):",
            '    text = msg.text.partition(" ")[2].strip()',
            "    if not text:",
            f'        {reply_fn}("Usage: /broadcast <message>")',
            "        return",
            f"    uids = {uids_expr}",
            "    sent_count = 0",
            "    for uid in uids:",
            "        try:",
            "            await bot.send_message(uid, text)",
            "            sent_count += 1",
            "        except Exception:",
            "            pass",
            f'    {reply_fn}(f"📣 Broadcast sent to {{sent_count}} users!")',
        ]

    if "ban_sys" in feats:
        lines += [
            "",
            '@bot.cmd("ban", doc="Ban a user ID (Admin)")',
            "@bot.admin()",
            f"async def on_ban({arg_sig}):",
            "    parts = msg.text.split()",
            "    if len(parts) < 2:",
            f'        {reply_fn}("Usage: /ban <user_id>")',
            "        return",
            "    uid = int(parts[1])",
            "    await db.user.ban(uid)" if "mongo" in feats else "    BANNED_USERS.add(uid)",
            f'    {reply_fn}(f"🚫 Banned user {{uid}}")',
            "",
            '@bot.cmd("unban", doc="Unban a user ID (Admin)")',
            "@bot.admin()",
            f"async def on_unban({arg_sig}):",
            "    parts = msg.text.split()",
            "    if len(parts) < 2:",
            f'        {reply_fn}("Usage: /unban <user_id>")',
            "        return",
            "    uid = int(parts[1])",
            "    await db.user.unban(uid)" if "mongo" in feats else "    BANNED_USERS.discard(uid)",
            f'    {reply_fn}(f"✅ Unbanned user {{uid}}")',
        ]

    if "stats" in feats:
        count_expr = "await db.user.count()" if "mongo" in feats else "len(KNOWN_USERS)"
        lines += [
            "",
            '@bot.cmd("stats", doc="Bot statistics (Admin)")',
            "@bot.admin()",
            f"async def on_stats({arg_sig}):",
            "    up = int(time.time() - START_TIME)",
            f"    total = {count_expr}",
            f'    {reply_fn}(f"📊 <b>Bot Stats</b>\\n• Users: {{total}}\\n• Uptime: {{up}}s")',
        ]

    for c in custom_cmds:
        cname = c["cmd"].lstrip("/")
        creply = c["reply"].replace('"', '\\"')
        role = c.get("role", "all")
        fwd = c.get("forward_admin", False)
        lines += ["", f'@bot.cmd("{cname}", doc="Custom command")']
        if role == "admin":
            lines.append('@bot.admin(error="⛔ Admin only command.")')
        elif role == "auth":
            lines.append('@bot.auth(error="🔒 Authorized users only.")')
        lines.append(f"async def custom_{re.sub(r'[^a-zA-Z0-9_]', '_', cname)}({arg_sig}):")
        if fwd:
            lines.append(f'    await bot.to_admin(msg, note="User triggered /{cname}")')
        lines.append(f'    {reply_fn}("{creply}")')

    lines += [
        "",
        'if __name__ == "__main__":',
        '    print("🚀 Bot is starting...")',
    ]
    if is_web:
        lines.append("    start_web_server()")
    lines.append("    bot.run()")
    return "\n".join(lines) + "\n"


def generate_bot_zip(cfg: Dict[str, Any]) -> io.BytesIO:
    """
    Builds all project files and returns a BytesIO zip archive ready to send via Telegram.
    """
    fw = cfg.get("framework", "telebot")
    project_name = sanitize_name(cfg.get("bot_name", "my_telegram_bot"))

    if fw == "telebot":
        main_py = _build_telebot_main(cfg)
    elif fw == "pyrogram":
        main_py = _build_async_main(cfg, is_pyro=True)
    else:
        main_py = _build_async_main(cfg, is_pyro=False)

    env_content = _build_env(cfg)
    files = {
        f"{project_name}/main.py": main_py,
        f"{project_name}/requirements.txt": _build_requirements(cfg),
        f"{project_name}/Dockerfile": _build_dockerfile(cfg),
        f"{project_name}/docker-compose.yml": _build_compose(cfg),
        f"{project_name}/Procfile": _build_procfile(cfg),
        f"{project_name}/runtime.txt": _build_runtime(),
        f"{project_name}/render.yaml": _build_render_yaml(cfg),
        f"{project_name}/.env": env_content,
        f"{project_name}/.env.example": env_content,
        f"{project_name}/README.md": _build_readme(cfg),
    }

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in files.items():
            zf.writestr(arcname, content)
    buf.seek(0)
    buf.name = f"{project_name}.zip"
    return buf
