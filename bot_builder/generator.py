"""
bot_builder.generator - Generates complete, runnable Telegram Bot projects
(main.py, requirements.txt, Dockerfile, docker-compose.yml, Procfile, render.yaml,
runtime.txt, .env, README.md) and packages them into an in-memory .zip archive.
"""
import io
import re
import zipfile
from typing import Dict, Any, List
from so_compiler import compile_to_so, make_build_so_script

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
    "pdf_tools": "📄 PDF Tools (Watermark, Remove WM, Lock, Compress)",
    "pdf_vault": "📚 Channel PDF Vault & Search",
    "compile_so": "🔐 Compile to .so Binary (Hide Source)",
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
    if "pdf_vault" in feats:
        lines.append(f"PDF_CHANNEL={cfg.get('pdf_channel') or '@your_pdf_channel'}")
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
    if "pdf_tools" in cfg.get("features", []):
        reqs.append(f"git+https://github.com/{GITHUB_USER}/fastpdf.git")
    return "\n".join(reqs) + "\n"


def _build_dockerfile(cfg: Dict[str, Any]) -> str:
    port_line = "EXPOSE 8080\n\n" if cfg.get("deploy_mode") == "web" else ""
    has_so = "compile_so" in cfg.get("features", [])
    apt_pkgs = "git gcc python3-dev" if has_so else "git"
    so_step = (
        "RUN if [ -f bot_core.py ]; then \\\n"
        "      pip install --no-cache-dir cython && \\\n"
        "      python build_so.py build_ext --inplace && \\\n"
        "      rm -f bot_core.py bot_core.c build_so.py && \\\n"
        "      rm -rf build; \\\n"
        "    fi\n\n"
    ) if has_so else ""
    return (
        "FROM python:3.12-slim\n\n"
        "WORKDIR /app\n\n"
        "# git is required to install fast* packages from GitHub\n"
        f"RUN apt-get update && apt-get install -y --no-install-recommends {apt_pkgs} \\\n"
        "    && rm -rf /var/lib/apt/lists/*\n\n"
        "COPY requirements.txt .\n"
        "RUN pip install --no-cache-dir -r requirements.txt\n\n"
        "COPY . .\n\n"
        f"{so_step}"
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
    if "pdf_vault" in feats:
        env_vars.append("      - key: PDF_CHANNEL\n        sync: false")

    health = "    healthCheckPath: /health\n" if service_type == "web" else ""

    has_so = "compile_so" in feats
    build_cmd = (
        "pip install -r requirements.txt && if [ -f bot_core.py ]; then pip install cython && python build_so.py build_ext --inplace && rm -f bot_core.py bot_core.c build_so.py; fi"
        if has_so
        else "pip install -r requirements.txt"
    )

    return (
        "services:\n"
        f"  - type: {service_type}\n"
        f"    name: {name}\n"
        "    env: python\n"
        "    plan: free\n"
        f"    buildCommand: {build_cmd}\n"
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


def _emit_button_tuple(b: Dict[str, Any], cb_id: str) -> str:
    btext = b["text"].replace('"', '\\"')
    btype = b.get("type", "url" if b.get("is_url") else "alert")
    if btype == "url":
        btarget = b["target"].replace('"', '\\"')
        return f'("{btext}", "{btarget}")'
    return f'("{btext}", "{cb_id}")'


def _emit_input_block_sync(cb_id: str, b: Dict[str, Any]) -> List[str]:
    mode = b.get("input_mode", "step")
    fields = b.get("fields", ["ID", "Password"])
    btext = b["text"].replace('"', '\\"')
    lines = [
        "",
        f'@bot.click("{cb_id}")',
        f"def on_{cb_id}(call):",
        "    bot.answer_callback_query(call.id)",
    ]
    if mode == "star":
        fmt = "*".join(fields)
        lines += [
            f'    sent = bot.send_message(call.message.chat.id, "⭐ <b>{btext}</b>\\nSend in format: <code>{fmt}</code> (or /cancel):")',
            f"    def _on_star_{cb_id}(m, ctx):",
            '        parts = [p.strip() for p in m.text.split("*")]',
            f"        if len(parts) < {len(fields)}:",
            f'            bot.send_message(m.chat.id, "❌ Invalid format! Please use <code>{fmt}</code>")',
            "            return",
            f'        summary = "\\n".join(f"• <b>{{k}}:</b> <code>{{v}}</code>" for k, v in zip({fields!r}, parts))',
            f'        bot.alert_admin(f"📥 <b>{btext} Submission</b>\\nFrom: {{m.from_user.first_name}} (<code>{{m.from_user.id}}</code>)\\n\\n{{summary}}")',
            '        bot.send_message(m.chat.id, "✅ Submitted &amp; forwarded to Admin!")',
            f"    bot.ask(sent, [_on_star_{cb_id}])",
        ]
    else:
        first_f = fields[0].replace('"', '\\"')
        lines += [
            f'    sent = bot.send_message(call.message.chat.id, "📝 <b>{btext}</b>\\nEnter <b>{first_f}</b> (or /cancel):")',
        ]
        step_names = []
        for fi, fname in enumerate(fields):
            sfn = f"_step_{cb_id}_{fi}"
            step_names.append(sfn)
            safe_fname = fname.replace('"', '\\"')
            lines.append(f"    def {sfn}(m, ctx):")
            lines.append(f'        ctx["{safe_fname}"] = m.text.strip()')
            if fi + 1 < len(fields):
                next_f = fields[fi + 1].replace('"', '\\"')
                lines.append(f'        bot.send_message(m.chat.id, "Enter <b>{next_f}</b>:")')
            else:
                lines += [
                    '        summary = "\\n".join(f"• <b>{k}:</b> <code>{v}</code>" for k, v in ctx.items())',
                    f'        bot.alert_admin(f"📥 <b>{btext} Submission</b>\\nFrom: {{m.from_user.first_name}} (<code>{{m.from_user.id}}</code>)\\n\\n{{summary}}")',
                    '        bot.send_message(m.chat.id, "✅ Submitted &amp; forwarded to Admin!")',
                ]
        lines.append(f"    bot.ask(sent, [{', '.join(step_names)}])")
    return lines


def _emit_input_block_async(cb_id: str, b: Dict[str, Any], call_sig: str) -> List[str]:
    mode = b.get("input_mode", "step")
    fields = b.get("fields", ["ID", "Password"])
    btext = b["text"].replace('"', '\\"')
    lines = [
        "",
        f'@bot.click("{cb_id}")',
        f"async def on_{cb_id}({call_sig}):",
        "    await call.answer()",
        "    uid = call.from_user.id",
    ]
    if mode == "star":
        fmt = "*".join(fields)
        lines += [
            f'    INPUT_STATE[uid] = {{"mode": "star", "label": "{btext}", "fields": {fields!r}}}',
            f'    await bot.send_message(call.message.chat.id, "⭐ <b>{btext}</b>\\nSend in format: <code>{fmt}</code>:")',
        ]
    else:
        first_f = fields[0].replace('"', '\\"')
        lines += [
            f'    INPUT_STATE[uid] = {{"mode": "step", "label": "{btext}", "fields": {fields!r}, "idx": 0, "data": {{}}}}',
            f'    await bot.send_message(call.message.chat.id, "📝 <b>{btext}</b>\\nEnter <b>{first_f}</b>:")',
        ]
    return lines


def _emit_custom_commands(
    custom_cmds: List[Dict[str, Any]],
    is_async: bool = False,
    is_pyro: bool = False,
    reply_fn: str = "bot.send_message",
    arg_sig: str = "msg",
    call_sig: str = "call",
) -> List[str]:
    lines: List[str] = []
    has_async_input = False

    for c in custom_cmds:
        cname = c["cmd"].lstrip("/")
        safe_name = re.sub(r"[^a-zA-Z0-9_]", "_", cname)
        creply = c["reply"].replace('"', '\\"')
        role = c.get("role", "all")
        fwd = c.get("forward_admin", False)
        btns = c.get("buttons", [])
        cols = c.get("cols", 2)
        prot = c.get("protect", False)
        autodel = c.get("auto_delete", 0)

        kb_fn = f"_kb_{safe_name}"
        if btns:
            btn_tuples = [_emit_button_tuple(b, f"cc_{safe_name}_{idx}") for idx, b in enumerate(btns)]
            lines += [
                "",
                f"def {kb_fn}():",
                f"    return ikb([{', '.join(btn_tuples)}], cols={cols})",
            ]

        lines += ["", f'@bot.cmd("{cname}", doc="Custom command")']
        if role == "admin":
            lines.append('@bot.admin(error="⛔ Admin only command.")')
        elif role == "auth":
            lines.append('@bot.auth(error="🔒 Authorized users only.")')

        async_kw = "async " if is_async else ""
        await_kw = "await " if is_async else ""
        lines.append(f"{async_kw}def custom_{safe_name}({arg_sig}):")
        if fwd:
            lines.append(f'    {await_kw}bot.to_admin(msg, note="User triggered /{cname}")')

        lines.append(f"    kb = {kb_fn}() if {bool(btns)} else None")
        if autodel > 0:
            lines.append(f'    {await_kw}bot.send_temp(msg.chat.id, "{creply}", sec={autodel}, menu=kb)')
        elif prot:
            lines.append(f'    {await_kw}bot.send_safe(msg.chat.id, "{creply}", menu=kb)')
        elif is_async:
            lines.append(f'    {reply_fn}("{creply}", reply_markup=kb)')
        else:
            lines.append(f'    bot.send_message(msg.chat.id, "{creply}", reply_markup=kb)')

        # Back handler if any button is a submenu
        if any(b.get("type") == "submenu" for b in btns):
            lines += [
                "",
                f'@bot.click("back_{safe_name}")',
                f"{async_kw}def on_back_{safe_name}({call_sig}):",
                f'    {await_kw}bot.edit_message_text("{creply}", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup={kb_fn}())',
                f"    {await_kw}bot.answer_callback_query(call.id)" if not is_async else "    await call.answer()",
            ]

        for idx, b in enumerate(btns):
            cb_id = f"cc_{safe_name}_{idx}"
            btype = b.get("type", "url" if b.get("is_url") else "alert")
            if btype == "alert":
                cb_reply = b["target"].replace('"', '\\"')
                lines += [
                    "",
                    f'@bot.click("{cb_id}")',
                    f"{async_kw}def on_{cb_id}({call_sig}):",
                    (f'    await call.answer("{cb_reply[:180]}", show_alert=True)' if is_async else f'    bot.answer_callback_query(call.id, "{cb_reply[:180]}", show_alert=True)'),
                ]
            elif btype == "input":
                if is_async:
                    has_async_input = True
                    lines += _emit_input_block_async(cb_id, b, call_sig)
                else:
                    lines += _emit_input_block_sync(cb_id, b)
            elif btype == "submenu":
                subs = b.get("sub_buttons", [])
                scols = b.get("sub_cols", 2)
                sub_tuples = [_emit_button_tuple(sb, f"sub_{cb_id}_{si}") for si, sb in enumerate(subs)]
                sub_tuples.append(f'("⬅️ Back", "back_{safe_name}")')
                btext = b["text"].replace('"', '\\"')
                lines += [
                    "",
                    f'@bot.click("{cb_id}")',
                    f"{async_kw}def on_{cb_id}({call_sig}):",
                    f"    sub_kb = ikb([{', '.join(sub_tuples)}], cols={scols})",
                    f'    {await_kw}bot.edit_message_text("📂 <b>{btext}</b>\\nChoose an option:", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=sub_kb)',
                    ("    await call.answer()" if is_async else "    bot.answer_callback_query(call.id)"),
                ]
                for si, sb in enumerate(subs):
                    sub_id = f"sub_{cb_id}_{si}"
                    stype = sb.get("type", "alert")
                    if stype == "alert":
                        sreply = sb["target"].replace('"', '\\"')
                        lines += [
                            "",
                            f'@bot.click("{sub_id}")',
                            f"{async_kw}def on_{sub_id}({call_sig}):",
                            ("    await call.answer(\"" + sreply[:180] + "\", show_alert=True)" if is_async else f'    bot.answer_callback_query(call.id, "{sreply[:180]}", show_alert=True)'),
                        ]
                    elif stype == "input":
                        if is_async:
                            has_async_input = True
                            lines += _emit_input_block_async(sub_id, sb, call_sig)
                        else:
                            lines += _emit_input_block_sync(sub_id, sb)

    if is_async and has_async_input:
        deco = (
            "@bot.on_message(filters.text & filters.create(lambda _, __, m: m.from_user and m.from_user.id in INPUT_STATE))"
            if is_pyro
            else "@bot.dp.message(lambda m: m.text and m.from_user and m.from_user.id in INPUT_STATE)"
        )
        lines += [
            "",
            deco,
            f"async def on_custom_input_text({arg_sig}):",
            "    uid = msg.from_user.id",
            "    st = INPUT_STATE.get(uid)",
            "    if not st:",
            "        return",
            '    if st["mode"] == "star":',
            '        parts = [p.strip() for p in msg.text.split("*")]',
            '        fields = st["fields"]',
            "        if len(parts) < len(fields):",
            '            fmt = "*".join(fields)',
            f'            {reply_fn}(f"❌ Invalid format! Use <code>{{fmt}}</code>")',
            "            return",
            "        INPUT_STATE.pop(uid, None)",
            '        summary = "\\n".join(f"• <b>{k}:</b> <code>{v}</code>" for k, v in zip(fields, parts))',
            '        await bot.alert_admin(f"📥 <b>{st[\'label\']} Submission</b>\\nFrom: {msg.from_user.first_name} (<code>{uid}</code>)\\n\\n{summary}")',
            f'        {reply_fn}("✅ Submitted &amp; forwarded to Admin!")',
            "    else:",
            '        idx = st["idx"]',
            '        fields = st["fields"]',
            '        st["data"][fields[idx]] = msg.text.strip()',
            "        if idx + 1 < len(fields):",
            '            st["idx"] = idx + 1',
            '            next_f = fields[idx + 1]',
            f'            {reply_fn}(f"Enter <b>{{next_f}}</b>:")',
            "        else:",
            "            INPUT_STATE.pop(uid, None)",
            '            summary = "\\n".join(f"• <b>{k}:</b> <code>{v}</code>" for k, v in st["data"].items())',
            '            await bot.alert_admin(f"📥 <b>{st[\'label\']} Submission</b>\\nFrom: {msg.from_user.first_name} (<code>{uid}</code>)\\n\\n{summary}")',
            f'            {reply_fn}("✅ Submitted &amp; forwarded to Admin!")',
        ]
    return lines


def _build_telebot_main(cfg: Dict[str, Any]) -> str:
    feats = set(cfg.get("features", []))
    custom_cmds: List[Dict[str, Any]] = cfg.get("custom_cmds", [])
    name = cfg.get("bot_name", "My Bot")
    is_web = cfg.get("deploy_mode") == "web"

    imports = ["import os", "import time", "import json", "import tempfile", "from dotenv import load_dotenv", "from fasttg import FastBot, ikb, menu"]
    if "mongo" in feats:
        imports.append("from fastmon import FastMon")
    if "pdf_tools" in feats:
        imports.append("import fastpdf")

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

    lines += ["INPUT_STATE = {}"]

    if "pdf_tools" in feats or "pdf_vault" in feats:
        lines += ["PDF_STATE = {}"]

    if "pdf_vault" in feats:
        lines += [
            'PDF_CHANNEL = os.getenv("PDF_CHANNEL", "@your_pdf_channel")',
            'PDF_INDEX_FILE = "pdf_index.json"',
            "def _load_pdf_index():",
            "    if os.path.exists(PDF_INDEX_FILE):",
            "        try:",
            '            with open(PDF_INDEX_FILE, "r", encoding="utf-8") as f:',
            "                return json.load(f)",
            "        except Exception:",
            "            pass",
            "    return []",
            "def _save_pdf_index(items):",
            '    with open(PDF_INDEX_FILE, "w", encoding="utf-8") as f:',
            "        json.dump(items, f, indent=2)",
        ]

    if "force_join" in feats:
        lines += ['FORCE_CHANNEL = os.getenv("FORCE_CHANNEL", "@your_channel")']

    if "pdf_vault" in feats:
        lines += [
            'PDF_CHANNEL = os.getenv("PDF_CHANNEL", "@your_pdf_channel")',
            'PDF_INDEX_FILE = "pdf_index.json"',
            "def _load_pdf_index():",
            "    if os.path.exists(PDF_INDEX_FILE):",
            "        try:",
            '            with open(PDF_INDEX_FILE, "r", encoding="utf-8") as f:',
            "                return json.load(f)",
            "        except Exception:",
            "            pass",
            "    return []",
            "def _save_pdf_index(items):",
            '    with open(PDF_INDEX_FILE, "w", encoding="utf-8") as f:',
            "        json.dump(items, f, indent=2)",
        ]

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
        if "pdf_tools" in feats:
            btn_rows.append('"📄 PDF Tools"')
        if "pdf_vault" in feats:
            btn_rows.append('"🔍 Search PDF"')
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

    if "pdf_tools" in feats:
        lines += [
            "",
            '@bot.text("📄 PDF Tools")',
            '@bot.cmd("pdf", doc="Open PDF tools menu")',
            "def on_pdf_menu(msg):",
            "    kb = ikb([",
            '        [("💧 Add Watermark", "pdf:wm"), ("🧹 Remove Watermark", "pdf:nowm")],',
            '        [("🔒 Lock PDF", "pdf:lock"), ("🔓 Unlock PDF", "pdf:unlock")],',
            '        [("🗜️ Compress PDF", "pdf:comp"), ("🔢 Page Numbers", "pdf:num")],',
            '        [("📝 Extract Text", "pdf:txt"), ("ℹ️ PDF Info", "pdf:info")],',
            "    ])",
            '    bot.send_message(msg.chat.id, "📄 <b>PDF Tools</b>\\nChoose an action:", reply_markup=kb)',
            "",
            '@bot.click("pdf:")',
            "def on_pdf_action(call):",
            '    action = call.data.split(":")[1]',
            "    bot.answer_callback_query(call.id)",
            '    if action in ("wm", "nowm", "lock", "unlock"):',
            '        prompt_map = {"wm": "💧 Send watermark text:", "nowm": "🧹 Send watermark text to remove (or \'auto\'):", "lock": "🔒 Send password to lock PDF:", "unlock": "🔓 Send PDF password to unlock:"}',
            "        sent = bot.send_message(call.message.chat.id, prompt_map[action])",
            "        def _get_param(m, ctx):",
            '            ctx["param"] = m.text.strip()',
            '            bot.send_message(m.chat.id, "📎 Now send your PDF file (or /cancel):")',
            "        bot.ask(sent, [_get_param, lambda m, ctx: _process_pdf_file(m, action, ctx.get('param', ''))])",
            "    else:",
            '        sent = bot.send_message(call.message.chat.id, "📎 Send your PDF file (or /cancel):")',
            '        bot.ask(sent, [lambda m, ctx: _process_pdf_file(m, action, "")])',
            "",
            "def _process_pdf_file(msg, action, param):",
            '    if not msg.document or not (msg.document.file_name or "").lower().endswith(".pdf"):',
            '        bot.send_message(msg.chat.id, "❌ Please send a valid .pdf file.")',
            "        return",
            "    tmp_dir = tempfile.mkdtemp()",
            '    in_path = os.path.join(tmp_dir, "input.pdf")',
            '    out_path = os.path.join(tmp_dir, f"out_{msg.document.file_name}")',
            "    file_info = bot.get_file(msg.document.file_id)",
            "    with open(in_path, 'wb') as f:",
            "        f.write(bot.download_file(file_info.file_path))",
            "    try:",
            '        if action == "wm":',
            '            fastpdf.watermark(in_path, out_path, text=param or "CONFIDENTIAL")',
            '        elif action == "nowm":',
            '            fastpdf.remove_watermark(in_path, out_path, target_text=None if param.lower() == "auto" else param)',
            '        elif action == "lock":',
            "            fastpdf.lock(in_path, out_path, password=param)",
            '        elif action == "unlock":',
            "            fastpdf.unlock(in_path, out_path, password=param)",
            '        elif action == "comp":',
            "            fastpdf.compress(in_path, out_path)",
            '        elif action == "num":',
            "            fastpdf.page_numbers(in_path, out_path)",
            '        elif action == "txt":',
            "            txt = fastpdf.extract_text(in_path) or 'No text found.'",
            '            bot.send_message(msg.chat.id, f"📝 <b>Extracted Text:</b>\\n<pre>{txt[:3500]}</pre>")',
            "            return",
            '        elif action == "info":',
            "            meta = fastpdf.info(in_path)",
            '            bot.send_message(msg.chat.id, f"ℹ️ <b>PDF Info</b>\\n• Pages: {meta[\'pages\']}\\n• Size: {meta[\'size_kb\']} KB\\n• Encrypted: {meta[\'encrypted\']}")',
            "            return",
            '        with open(out_path, "rb") as doc_f:',
            "            bot.send_document(msg.chat.id, doc_f, caption='✅ Processed with fastpdf!')",
            "    except Exception as e:",
            '        bot.send_message(msg.chat.id, f"❌ Error: {e}")',
        ]

    if "pdf_vault" in feats:
        protect_flag = "True" if "protect" in feats else "False"
        lines += [
            "",
            '@bot.cmd("addpdf", doc="Upload PDF to Channel Vault (Admin)")',
            "@bot.admin()",
            "def on_add_pdf(msg):",
            '    sent = bot.send_message(msg.chat.id, "📤 Send the PDF file to store in the Channel Vault (or /cancel):")',
            "    def _save_pdf(m, ctx):",
            '        if not m.document or not (m.document.file_name or "").lower().endswith(".pdf"):',
            '            bot.send_message(m.chat.id, "❌ Please send a .pdf document.")',
            "            return",
            '        title = (m.caption or m.document.file_name or "Untitled").strip()',
            "        copied = bot.copy_message(chat_id=PDF_CHANNEL, from_chat_id=m.chat.id, message_id=m.message_id)",
        ]
        if "mongo" in feats:
            lines += [
                '        db.col("pdfs").set(copied.message_id, title=title, file_name=m.document.file_name, msg_id=copied.message_id)',
            ]
        else:
            lines += [
                "        items = _load_pdf_index()",
                '        items.append({"title": title, "file_name": m.document.file_name, "msg_id": copied.message_id})',
                "        _save_pdf_index(items)",
            ]
        lines += [
            '        bot.send_message(m.chat.id, f"✅ Stored <b>{title}</b> in {PDF_CHANNEL}!")',
            "    bot.ask(sent, [_save_pdf])",
            "",
            '@bot.text("🔍 Search PDF")',
            '@bot.cmd("search", doc="Search PDFs in Vault: /search <keyword>")',
            "def on_search_pdf(msg):",
            '    q = msg.text.partition(" ")[2].strip() if msg.text.startswith("/search") else ""',
            "    if not q:",
            '        sent = bot.send_message(msg.chat.id, "🔍 Enter PDF name or keyword to search:")',
            "        bot.ask(sent, [lambda m, ctx: _run_pdf_search(m.chat.id, m.text.strip())])",
            "        return",
            "    _run_pdf_search(msg.chat.id, q)",
            "",
            "def _run_pdf_search(chat_id, query):",
        ]
        if "mongo" in feats:
            lines += [
                '    all_docs = db.col("pdfs").find()',
                '    matches = [d for d in all_docs if query.lower() in d.get("title", "").lower() or query.lower() in d.get("file_name", "").lower()][:10]',
            ]
        else:
            lines += [
                "    items = _load_pdf_index()",
                '    matches = [d for d in items if query.lower() in d.get("title", "").lower() or query.lower() in d.get("file_name", "").lower()][:10]',
            ]
        lines += [
            "    if not matches:",
            '        bot.send_message(chat_id, f"❌ No PDFs found matching <b>{query}</b>.")',
            "        return",
            '    kb = ikb([[(f"📄 {m[\'title\'][:40]}", f"getpdf:{m[\'msg_id\']}")] for m in matches])',
            '    bot.send_message(chat_id, f"📚 <b>Results for \'{query}\':</b>", reply_markup=kb)',
            "",
            '@bot.click("getpdf:")',
            "def on_get_pdf(call):",
            '    msg_id = int(call.data.split(":")[1])',
            '    bot.answer_callback_query(call.id, "Sending PDF...")',
            f"    bot.copy_post(PDF_CHANNEL, call.message.chat.id, msg_id, protect={protect_flag})",
        ]

    lines += _emit_custom_commands(custom_cmds, is_async=False)

    lines += [
        "",
        "def start_bot():",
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
        "",
        'if __name__ == "__main__":',
        "    start_bot()",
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
        "import json",
        "import tempfile",
        "from dotenv import load_dotenv",
        f"from {fw_pkg} import {fw_cls}, ikb, menu",
    ]
    if ("pdf_tools" in feats or "pdf_vault" in feats or any(
        b.get("type") == "input" or any(sb.get("type") == "input" for sb in b.get("sub_buttons", []))
        for c in custom_cmds for b in c.get("buttons", [])
    )):
        if is_pyro:
            lines.append("from pyrogram import filters")
        else:
            lines.append("from aiogram import F")
            lines.append("from aiogram.types import FSInputFile")
    if "pdf_tools" in feats:
        lines.append("import fastpdf")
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

    lines += ["INPUT_STATE = {}"]

    if "pdf_tools" in feats or "pdf_vault" in feats:
        lines += ["PDF_STATE = {}"]

    if "pdf_vault" in feats:
        lines += [
            'PDF_CHANNEL = os.getenv("PDF_CHANNEL", "@your_pdf_channel")',
            'PDF_INDEX_FILE = "pdf_index.json"',
            "def _load_pdf_index():",
            "    if os.path.exists(PDF_INDEX_FILE):",
            "        try:",
            '            with open(PDF_INDEX_FILE, "r", encoding="utf-8") as f:',
            "                return json.load(f)",
            "        except Exception:",
            "            pass",
            "    return []",
            "def _save_pdf_index(items):",
            '    with open(PDF_INDEX_FILE, "w", encoding="utf-8") as f:',
            "        json.dump(items, f, indent=2)",
        ]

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
        if "pdf_tools" in feats:
            btn_rows.append('"📄 PDF Tools"')
        if "pdf_vault" in feats:
            btn_rows.append('"🔍 Search PDF"')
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

    if "pdf_tools" in feats:
        lines += [
            "",
            '@bot.text("📄 PDF Tools")',
            '@bot.cmd("pdf", doc="Open PDF tools menu")',
            f"async def on_pdf_menu({arg_sig}):",
            "    kb = ikb([",
            '        [("💧 Add Watermark", "pdf:wm"), ("🧹 Remove Watermark", "pdf:nowm")],',
            '        [("🔒 Lock PDF", "pdf:lock"), ("🔓 Unlock PDF", "pdf:unlock")],',
            '        [("🗜️ Compress PDF", "pdf:comp"), ("🔢 Page Numbers", "pdf:num")],',
            '        [("📝 Extract Text", "pdf:txt"), ("ℹ️ PDF Info", "pdf:info")],',
            "    ])",
            f'    {reply_fn}("📄 <b>PDF Tools</b>\\nChoose an action:", reply_markup=kb)',
            "",
            '@bot.click("pdf:")',
            f"async def on_pdf_action({call_sig}):",
            '    action = call.data.split(":")[1]',
            "    uid = call.from_user.id",
            "    await call.answer()",
            '    if action in ("wm", "nowm", "lock", "unlock"):',
            '        PDF_STATE[uid] = {"action": action, "awaiting": "param", "param": ""}',
            '        prompt_map = {"wm": "💧 Send watermark text:", "nowm": "🧹 Send watermark text to remove (or \'auto\'):", "lock": "🔒 Send password to lock PDF:", "unlock": "🔓 Send PDF password to unlock:"}',
            "        await bot.send_message(call.message.chat.id, prompt_map[action])",
            "    else:",
            '        PDF_STATE[uid] = {"action": action, "awaiting": "file", "param": ""}',
            '        await bot.send_message(call.message.chat.id, "📎 Now send your PDF file:")',
            "",
            "@bot.text()",
            f"async def on_pdf_param_text({arg_sig}):",
            "    uid = msg.from_user.id",
            "    st = PDF_STATE.get(uid)",
            '    if st and st.get("awaiting") == "param" and msg.text and not msg.text.startswith("/"):',
            '        st["param"] = msg.text.strip()',
            '        st["awaiting"] = "file"',
            f'        {reply_fn}("📎 Now send your PDF file:")',
        ]

    if "pdf_vault" in feats:
        protect_flag = "True" if "protect" in feats else "False"
        lines += [
            "",
            '@bot.cmd("addpdf", doc="Upload PDF to Channel Vault (Admin)")',
            "@bot.admin()",
            f"async def on_add_pdf({arg_sig}):",
            '    PDF_STATE[msg.from_user.id] = {"action": "vault_add", "awaiting": "file"}',
            f'    {reply_fn}("📤 Send the PDF file to store in the Channel Vault:")',
            "",
            '@bot.text("🔍 Search PDF")',
            '@bot.cmd("search", doc="Search PDFs in Vault: /search <keyword>")',
            f"async def on_search_pdf({arg_sig}):",
            '    q = msg.text.partition(" ")[2].strip() if msg.text and msg.text.startswith("/search") else ""',
            "    if not q:",
            f'        {reply_fn}("🔍 Usage: <code>/search &lt;keyword&gt;</code>")',
            "        return",
        ]
        if "mongo" in feats:
            lines += [
                '    all_docs = await db.col("pdfs").find()',
                '    matches = [d for d in all_docs if q.lower() in d.get("title", "").lower() or q.lower() in d.get("file_name", "").lower()][:10]',
            ]
        else:
            lines += [
                "    items = _load_pdf_index()",
                '    matches = [d for d in items if q.lower() in d.get("title", "").lower() or q.lower() in d.get("file_name", "").lower()][:10]',
            ]
        lines += [
            "    if not matches:",
            f'        {reply_fn}(f"❌ No PDFs found matching <b>{{q}}</b>.")',
            "        return",
            '    kb = ikb([[(f"📄 {m[\'title\'][:40]}", f"getpdf:{m[\'msg_id\']}")] for m in matches])',
            f'    {reply_fn}(f"📚 <b>Results for \'{{q}}\':</b>", reply_markup=kb)',
            "",
            '@bot.click("getpdf:")',
            f"async def on_get_pdf({call_sig}):",
            '    msg_id = int(call.data.split(":")[1])',
            '    await call.answer("Sending PDF...")',
            f"    await bot.copy_post(PDF_CHANNEL, call.message.chat.id, msg_id, protect={protect_flag})",
        ]

    if "pdf_tools" in feats or "pdf_vault" in feats:
        doc_deco = "@bot.on_message(filters.document)" if is_pyro else "@bot.dp.message(F.document)"
        lines += [
            "",
            doc_deco,
            f"async def on_document_received({arg_sig}):",
            "    uid = msg.from_user.id",
            "    st = PDF_STATE.pop(uid, None)",
            "    if not st or not msg.document:",
            "        return",
            '    if not (msg.document.file_name or "").lower().endswith(".pdf"):',
            f'        {reply_fn}("❌ Please send a valid .pdf file.")',
            "        return",
            '    action = st.get("action")',
        ]
        if "pdf_vault" in feats:
            msg_id_expr = "msg.id" if is_pyro else "msg.message_id"
            copied_id_expr = "copied.id" if is_pyro else "copied.message_id"
            lines += [
                '    if action == "vault_add":',
                '        title = (msg.caption or msg.document.file_name or "Untitled").strip()',
                f"        copied = await bot.copy_message(chat_id=PDF_CHANNEL, from_chat_id=msg.chat.id, message_id={msg_id_expr})",
            ]
            if "mongo" in feats:
                lines += [
                    f'        await db.col("pdfs").set({copied_id_expr}, title=title, file_name=msg.document.file_name, msg_id={copied_id_expr})',
                ]
            else:
                lines += [
                    "        items = _load_pdf_index()",
                    f'        items.append({{"title": title, "file_name": msg.document.file_name, "msg_id": {copied_id_expr}}})',
                    "        _save_pdf_index(items)",
                ]
            lines += [
                f'        {reply_fn}(f"✅ Stored <b>{{title}}</b> in {{PDF_CHANNEL}}!")',
                "        return",
            ]
        if "pdf_tools" in feats:
            lines += [
                "    tmp_dir = tempfile.mkdtemp()",
                '    in_path = os.path.join(tmp_dir, "input.pdf")',
                '    out_path = os.path.join(tmp_dir, f"out_{msg.document.file_name}")',
            ]
            if is_pyro:
                lines.append("    await client.download_media(msg.document.file_id, file_name=in_path)")
            else:
                lines += [
                    "    file_obj = await bot.get_file(msg.document.file_id)",
                    "    await bot.download_file(file_obj.file_path, in_path)",
                ]
            lines += [
                '    param = st.get("param", "")',
                "    try:",
                '        if action == "wm":',
                '            fastpdf.watermark(in_path, out_path, text=param or "CONFIDENTIAL")',
                '        elif action == "nowm":',
                '            fastpdf.remove_watermark(in_path, out_path, target_text=None if param.lower() == "auto" else param)',
                '        elif action == "lock":',
                "            fastpdf.lock(in_path, out_path, password=param)",
                '        elif action == "unlock":',
                "            fastpdf.unlock(in_path, out_path, password=param)",
                '        elif action == "comp":',
                "            fastpdf.compress(in_path, out_path)",
                '        elif action == "num":',
                "            fastpdf.page_numbers(in_path, out_path)",
                '        elif action == "txt":',
                "            txt = fastpdf.extract_text(in_path) or 'No text found.'",
                f'            {reply_fn}(f"📝 <b>Extracted Text:</b>\\n<pre>{{txt[:3500]}}</pre>")',
                "            return",
                '        elif action == "info":',
                "            meta = fastpdf.info(in_path)",
                f'            {reply_fn}(f"ℹ️ <b>PDF Info</b>\\n• Pages: {{meta[\'pages\']}}\\n• Size: {{meta[\'size_kb\']}} KB\\n• Encrypted: {{meta[\'encrypted\']}}")',
                "            return",
                "        await bot.send_document(msg.chat.id, " + ("out_path" if is_pyro else "FSInputFile(out_path)") + ", caption='✅ Processed with fastpdf!')",
                "    except Exception as e:",
                f'        {reply_fn}(f"❌ Error: {{e}}")',
            ]

    lines += _emit_custom_commands(
        custom_cmds,
        is_async=True,
        is_pyro=is_pyro,
        reply_fn=reply_fn,
        arg_sig=arg_sig,
        call_sig=call_sig,
    )

    lines += [
        "",
        "def start_bot():",
        '    print("🚀 Bot is starting...")',
    ]
    if is_web:
        lines.append("    start_web_server()")
    lines += [
        "    bot.run()",
        "",
        'if __name__ == "__main__":',
        "    start_bot()",
    ]
    return "\n".join(lines) + "\n"


def generate_bot_zip(cfg: Dict[str, Any]) -> io.BytesIO:
    """
    Builds all project files and returns a BytesIO zip archive ready to send via Telegram.
    """
    fw = cfg.get("framework", "telebot")
    project_name = sanitize_name(cfg.get("bot_name", "my_telegram_bot"))

    if fw == "telebot":
        bot_code = _build_telebot_main(cfg)
    elif fw == "pyrogram":
        bot_code = _build_async_main(cfg, is_pyro=True)
    else:
        bot_code = _build_async_main(cfg, is_pyro=False)

    env_content = _build_env(cfg)
    files = {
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

    if "compile_so" in cfg.get("features", []):
        files[f"{project_name}/main.py"] = (
            "import bot_core\n\n"
            'if __name__ == "__main__":\n'
            "    bot_core.start_bot()\n"
        )
        compiled = compile_to_so(bot_code, "bot_core")
        if compiled:
            so_name, so_bytes = compiled
            files[f"{project_name}/{so_name}"] = so_bytes
        else:
            files[f"{project_name}/bot_core.py"] = bot_code
            files[f"{project_name}/build_so.py"] = make_build_so_script("bot_core")
    else:
        files[f"{project_name}/main.py"] = bot_code

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for arcname, content in files.items():
            zf.writestr(arcname, content)
    buf.seek(0)
    buf.name = f"{project_name}.zip"
    return buf
