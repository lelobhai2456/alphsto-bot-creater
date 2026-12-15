"""
bot_builder/main.py - Full Telegram Bot Builder with Plan Validity,
Interactive Inline Keyboards, Hosting Modes (Worker/Web/Render/Heroku),
Admin-Only & Forward-to-Admin Custom Commands, and ZIP Project Generator.
Built using fasttg.
"""
import os
from typing import Dict, Any
from fasttg import FastBot, ikb, menu

from plans import PlanManager
from generator import FRAMEWORKS, DEPLOY_MODES, FEATURES, generate_bot_zip, sanitize_name

BOT_TOKEN = os.getenv("BOT_TOKEN", "8648651256:AAFzJDOZzr564bMB3zmnSAZVdJWLRnd27z0")
ADMIN_IDS = [int(x.strip()) for x in os.getenv("ADMIN_IDS", "2102848220").split(",") if x.strip()]

bot = FastBot(token=BOT_TOKEN, admin_ids=ADMIN_IDS)
plans = PlanManager(file_path=os.path.join(os.path.dirname(__file__), "plans.json"))

# Stores in-progress /create wizard state per user_id
drafts: Dict[int, Dict[str, Any]] = {}
# Temporary holder for custom command being built
pending_cmd: Dict[int, Dict[str, Any]] = {}
# Temporary holder for button / submenu being built
pending_btn: Dict[int, Dict[str, Any]] = {}


def _main_menu(uid: int):
    rows = [["🛠️ Create New Bot", "📅 My Plan"], ["❓ Help"]]
    if bot.is_admin(uid):
        rows.append(["👑 Admin Plans"])
    return menu(rows)


def _framework_keyboard():
    return ikb([
        [("🤖 TeleBot (Sync - fasttg)", "fw:telebot")],
        [("⚡ Pyrogram (MTProto - fast_pyrogram)", "fw:pyrogram")],
        [("🚀 Aiogram 3 (Async - fast_aiogram)", "fw:aiogram")],
    ])


def _deploy_keyboard():
    return ikb([
        [("⚙️ Background Worker (Polling)", "deploy:worker")],
        [("🌐 Web Service + Keep-Alive (Render/Heroku)", "deploy:web")],
        [("⬅️ Back to Frameworks", "step:fw")],
    ])


def _features_keyboard(uid: int):
    draft = drafts.get(uid, {})
    selected = set(draft.get("features", []))
    custom_count = len(draft.get("custom_cmds", []))

    rows = []
    for key, label in FEATURES.items():
        mark = "✅" if key in selected else "⬜"
        rows.append([(f"{mark} {label}", f"toggle:{key}")])

    rows.append([(f"➕ Add Custom Command ({custom_count} added)", "step:custom_cmd")])
    rows.append([("⬅️ Back", "step:deploy"), ("✅ Done (Next)", "step:details")])
    return ikb(rows)


def _format_cmd_preview(c: Dict[str, Any]) -> str:
    btns = c.get("buttons", [])
    cols = c.get("cols", 2)
    tags = [c.get("role", "all")]
    if c.get("protect"):
        tags.append("🛡️Protect")
    if c.get("auto_delete", 0) > 0:
        tags.append(f"⏳{c['auto_delete']}s")
    if c.get("forward_admin"):
        tags.append("📩Fwd")
    header = f"• <code>/{c['cmd']}</code> ({' | '.join(tags)} | {cols}/row)"
    if not btns:
        return header + "\n  <i>No inline buttons</i>"
    rows = []
    for i in range(0, len(btns), cols):
        chunk = btns[i:i + cols]
        row_str = " ".join(f"[{b['text']}]" for b in chunk)
        rows.append(f"  ↳ {row_str}")
        for b in chunk:
            if b.get("type") == "submenu" and b.get("sub_buttons"):
                subs = ", ".join(sb["text"] for sb in b["sub_buttons"])
                rows.append(f"     └ 📂 {b['text']}: {subs}")
    return header + "\n" + "\n".join(rows)


def _features_text(uid: int) -> str:
    draft = drafts.get(uid, {})
    fw = draft.get("framework", "telebot")
    dm = draft.get("deploy_mode", "worker")
    fw_info = FRAMEWORKS[fw]
    dm_info = DEPLOY_MODES[dm]
    custom_cmds = draft.get("custom_cmds", [])
    cmd_section = ""
    if custom_cmds:
        previews = "\n".join(_format_cmd_preview(c) for c in custom_cmds)
        cmd_section = f"\n\n📋 <b>Created Commands &amp; Inline Keyboards:</b>\n{previews}"
    return (
        f"⚙️ <b>Framework:</b> {fw_info['title']}\n"
        f"🖥️ <b>Hosting:</b> {dm_info['title']}"
        f"{cmd_section}\n\n"
        f"<b>Select features to include in your bot:</b>\n"
        f"Tap buttons below to toggle, add custom commands, then click <b>✅ Done (Next)</b>."
    )


# =====================================================================
# 1. START, PLAN CHECK & ACCESS REQUESTS
# =====================================================================
@bot.cmd("start", doc="Start the Bot Builder")
def on_start(msg):
    uid = msg.from_user.id
    valid, status = plans.is_valid(uid, ADMIN_IDS)

    if valid:
        bot.send_message(
            msg.chat.id,
            f"👋 <b>Welcome to Bot Builder!</b>\n\n"
            f"{status}\n\n"
            f"Use /create or tap <b>🛠️ Create New Bot</b> to generate your custom Telegram bot ZIP.",
            reply_markup=_main_menu(uid),
        )
    else:
        kb = ikb([[("🙋 Request Plan Access", f"req_plan:{uid}")]])
        bot.send_message(
            msg.chat.id,
            f"🔒 <b>Plan Required</b>\n\n"
            f"{status}\n\n"
            f"Your Telegram ID: <code>{uid}</code>\n"
            f"Click below to request a time-valid plan from the Admin:",
            reply_markup=kb,
        )


@bot.text("📅 My Plan")
@bot.cmd("myplan", doc="Check your plan validity")
def on_myplan(msg):
    uid = msg.from_user.id
    valid, status = plans.is_valid(uid, ADMIN_IDS)
    if valid:
        bot.send_message(msg.chat.id, f"📅 <b>Your Plan Status</b>\n\n{status}")
    else:
        kb = ikb([[("🙋 Request Plan / Renew", f"req_plan:{uid}")]])
        bot.send_message(msg.chat.id, f"📅 <b>Your Plan Status</b>\n\n{status}", reply_markup=kb)


@bot.text("❓ Help")
@bot.cmd("help", doc="How to use Bot Builder")
def on_help(msg):
    bot.send_message(
        msg.chat.id,
        "📖 <b>How to Build a Bot</b>\n"
        "1. Ensure you have an active plan (/myplan).\n"
        "2. Send /create and pick a framework (TeleBot, Pyrogram, or Aiogram 3).\n"
        "3. Pick hosting mode (Background Worker or Web Service for Render/Heroku).\n"
        "4. Toggle features &amp; add custom commands (with Admin-only &amp; Forward-to-Admin options).\n"
        "5. Enter Bot Name, Token &amp; Admin ID to download your ready-to-deploy <code>.zip</code>!",
    )


@bot.click("req_plan:")
def on_req_plan(call):
    uid = int(call.data.split(":")[1])
    user = call.from_user
    bot.answer_callback_query(call.id, "📩 Plan request sent to Admin!")

    kb = ikb([
        [("✅ 7 Days", f"grant:{uid}:7"), ("✅ 30 Days", f"grant:{uid}:30")],
        [("✅ 90 Days", f"grant:{uid}:90"), ("♾️ Lifetime", f"grant:{uid}:0")],
        [("❌ Reject", f"deny:{uid}")],
    ])
    bot.alert_admin(
        f"🔔 <b>New Plan Request</b>\n"
        f"• <b>User:</b> {user.first_name} (@{user.username or 'N/A'})\n"
        f"• <b>ID:</b> <code>{uid}</code>\n\n"
        f"Select plan validity to grant:",
        menu=kb,
    )


# =====================================================================
# 2. ADMIN PLAN MANAGEMENT
# =====================================================================
@bot.click("grant:")
@bot.admin(error="⛔ Admin only.")
def on_grant_click(call):
    _, uid_str, days_str = call.data.split(":")
    uid = int(uid_str)
    days = float(days_str)

    rec = plans.grant_plan(uid, days=days, granted_by=call.from_user.id)
    bot.answer_callback_query(call.id, f"Granted {rec['plan_name']} to {uid}!")
    bot.edit_message_text(
        f"✅ Granted <b>{rec['plan_name']}</b> to user <code>{uid}</code>.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
    )
    try:
        bot.send_message(
            uid,
            f"🎉 <b>Plan Activated!</b>\n"
            f"Admin granted you: <b>{rec['plan_name']}</b>.\n"
            f"Send /create to build your first bot!",
            reply_markup=_main_menu(uid),
        )
    except Exception:
        pass


@bot.click("deny:")
@bot.admin(error="⛔ Admin only.")
def on_deny_click(call):
    uid = int(call.data.split(":")[1])
    bot.answer_callback_query(call.id, "Request rejected.")
    bot.edit_message_text(
        f"❌ Plan request from <code>{uid}</code> rejected.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
    )
    try:
        bot.send_message(uid, "❌ Your plan request was declined by the Admin.")
    except Exception:
        pass


@bot.cmd("addplan", doc="Grant plan: /addplan <user_id> <days> (0=lifetime)")
@bot.admin()
def cmd_addplan(msg):
    parts = msg.text.split()
    if len(parts) < 3:
        bot.reply_to(msg, "Usage: <code>/addplan &lt;user_id&gt; &lt;days&gt;</code> (use 0 for Lifetime)")
        return
    try:
        uid = int(parts[1])
        days = float(parts[2])
    except ValueError:
        bot.reply_to(msg, "❌ Invalid user_id or days.")
        return

    rec = plans.grant_plan(uid, days=days, granted_by=msg.from_user.id)
    bot.reply_to(msg, f"✅ Granted <b>{rec['plan_name']}</b> to <code>{uid}</code>.")
    try:
        bot.send_message(uid, f"🎉 Your plan <b>{rec['plan_name']}</b> is now active! Send /create.")
    except Exception:
        pass


@bot.cmd("revoke", doc="Revoke plan: /revoke <user_id>")
@bot.admin()
def cmd_revoke(msg):
    parts = msg.text.split()
    if len(parts) < 2:
        bot.reply_to(msg, "Usage: <code>/revoke &lt;user_id&gt;</code>")
        return
    uid = int(parts[1])
    if plans.revoke_plan(uid):
        bot.reply_to(msg, f"🗑️ Revoked plan for <code>{uid}</code>.")
    else:
        bot.reply_to(msg, "⚠️ User had no active plan.")


@bot.text("👑 Admin Plans")
@bot.cmd("users", doc="List all user plans (Admin)")
@bot.admin()
def cmd_users(msg):
    all_plans = plans.list_all()
    if not all_plans:
        bot.reply_to(msg, "📭 No plans recorded yet.\nUse <code>/addplan &lt;user_id&gt; &lt;days&gt;</code> to add one.")
        return

    lines = ["👥 <b>User Plans:</b>\n"]
    for rec in all_plans:
        uid = rec["user_id"]
        valid, status = plans.is_valid(uid)
        icon = "🟢" if valid else "🔴"
        first_line = status.splitlines()[0]
        lines.append(f"{icon} <code>{uid}</code> — {first_line}")
    bot.reply_to(msg, "\n".join(lines))


# =====================================================================
# 3. /create WIZARD (Framework -> Hosting -> Features -> Details -> ZIP)
# =====================================================================
@bot.text("🛠️ Create New Bot")
@bot.cmd("create", doc="Create a new Telegram bot")
def cmd_create(msg):
    uid = msg.from_user.id
    valid, status = plans.is_valid(uid, ADMIN_IDS)
    if not valid:
        kb = ikb([[("🙋 Request Plan Access", f"req_plan:{uid}")]])
        bot.send_message(
            msg.chat.id,
            f"🔒 <b>Active Plan Required to use /create</b>\n\n{status}",
            reply_markup=kb,
        )
        return

    drafts[uid] = {
        "framework": "telebot",
        "deploy_mode": "worker",
        "features": ["ikb", "menu"],
        "custom_cmds": [],
        "bot_name": "",
        "bot_token": "",
        "admin_ids": str(uid),
        "api_id": "",
        "api_hash": "",
        "mongo_uri": "",
        "force_channel": "",
        "pdf_channel": "",
    }
    bot.send_message(
        msg.chat.id,
        "🛠️ <b>Step 1: Choose Bot Framework</b>\n\n"
        "• <b>TeleBot</b> — Simple sync bot + <code>bot.ask</code> wizard\n"
        "• <b>Pyrogram</b> — Async MTProto (2GB files, fast media)\n"
        "• <b>Aiogram 3</b> — High-traffic modern async bot",
        reply_markup=_framework_keyboard(),
    )


@bot.click("step:fw")
def on_back_fw(call):
    bot.edit_message_text(
        "🛠️ <b>Step 1: Choose Bot Framework</b>",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=_framework_keyboard(),
    )
    bot.answer_callback_query(call.id)


@bot.click("fw:")
def on_choose_fw(call):
    uid = call.from_user.id
    fw = call.data.split(":")[1]
    if uid not in drafts:
        drafts[uid] = {"features": ["ikb", "menu"], "custom_cmds": [], "deploy_mode": "worker"}
    drafts[uid]["framework"] = fw

    bot.edit_message_text(
        f"🖥️ <b>Step 2: Choose Hosting / Deployment Mode</b>\n\n"
        f"• <b>Background Worker:</b> Standard polling (Heroku/Render Worker, VPS, Docker)\n"
        f"• <b>Web Service + Keep-Alive:</b> Includes a built-in HTTP <code>/health</code> server on <code>$PORT</code> (Render Free Web, Heroku Web, Koyeb, Railway)",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=_deploy_keyboard(),
    )
    bot.answer_callback_query(call.id, f"Selected {FRAMEWORKS[fw]['title']}")


@bot.click("step:deploy")
def on_back_deploy(call):
    bot.edit_message_text(
        "🖥️ <b>Step 2: Choose Hosting / Deployment Mode</b>",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=_deploy_keyboard(),
    )
    bot.answer_callback_query(call.id)


@bot.click("deploy:")
def on_choose_deploy(call):
    uid = call.from_user.id
    mode = call.data.split(":")[1]
    if uid not in drafts:
        bot.answer_callback_query(call.id, "Session expired. Send /create.", show_alert=True)
        return
    drafts[uid]["deploy_mode"] = mode

    bot.edit_message_text(
        _features_text(uid),
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=_features_keyboard(uid),
    )
    bot.answer_callback_query(call.id, f"Hosting: {DEPLOY_MODES[mode]['title']}")


@bot.click("toggle:")
def on_toggle_feature(call):
    uid = call.from_user.id
    feat = call.data.split(":")[1]
    if uid not in drafts:
        bot.answer_callback_query(call.id, "Session expired. Send /create again.", show_alert=True)
        return

    feats = drafts[uid]["features"]
    if feat in feats:
        feats.remove(feat)
    else:
        feats.append(feat)

    bot.edit_message_text(
        _features_text(uid),
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=_features_keyboard(uid),
    )
    bot.answer_callback_query(call.id)


# --- Custom Command Adder (Alignment, Nested Sub-Menus, ID*Pass / Step Forms, Protect, Auto-Delete, Role & Forward) ---
def _cmd_options_kb(uid: int):
    c = pending_cmd[uid]
    btn_count = len(c.get("buttons", []))
    cols = c.get("cols", 2)
    prot = "ON 🛡️" if c.get("protect") else "OFF"
    autodel = f"{c['auto_delete']}s ⏳" if c.get("auto_delete", 0) > 0 else "OFF"
    role_map = {"all": "🌍 Everyone", "auth": "✅ Auth Only", "admin": "👑 Admin Only"}
    role_lbl = role_map.get(c.get("role", "all"), "🌍 Everyone")
    fwd = "ON 📩" if c.get("forward_admin") else "OFF"

    return ikb([
        [(f"🔘 Add Inline Button ({btn_count} added)", "cmd_ikb:add")],
        [(f"📐 Alignment: {cols} per row", "cmd_opt:cols"), ("👁️ Live Preview", "cmd_opt:preview")],
        [(f"🛡️ Protect Content: {prot}", "cmd_opt:protect"), (f"⏳ Auto-Delete: {autodel}", "cmd_opt:autodel")],
        [(f"🔐 Access: {role_lbl}", "cmd_opt:role"), (f"📩 Fwd Admin: {fwd}", "cmd_opt:fwd")],
        [("❌ Cancel", "cmd_opt:cancel"), ("✅ Save Command", "cmd_opt:save")],
    ])


def _cmd_options_text(uid: int) -> str:
    c = pending_cmd[uid]
    return (
        f"⚙️ <b>Configure Command <code>/{c['cmd']}</code></b>\n"
        f"• <b>Reply:</b> {c['reply'][:80]}\n\n"
        f"<b>Live Layout Preview:</b>\n"
        f"{_format_cmd_preview(c)}\n\n"
        f"Tap <b>👁️ Live Preview</b> to see the actual buttons, or <b>✅ Save Command</b> when ready:"
    )


def _submenu_kb(uid: int):
    b = pending_btn[uid]
    cnt = len(b.get("sub_buttons", []))
    scols = b.get("sub_cols", 2)
    return ikb([
        [(f"➕ Add Sub-Button ({cnt} added)", "sub_btn:add")],
        [(f"📐 Sub-Menu Alignment: {scols} per row", "sub_btn:cols")],
        [("✅ Done Sub-Menu", "sub_btn:done")],
    ])


def _submenu_text(uid: int) -> str:
    b = pending_btn[uid]
    subs = ", ".join(f"{sb['text']} ({sb.get('type', 'alert')})" for sb in b.get("sub_buttons", [])) or "None"
    return (
        f"📂 <b>Nested Sub-Menu for Button: <code>{b['text']}</code></b>\n"
        f"• <b>Alignment:</b> {b.get('sub_cols', 2)} per row\n"
        f"• <b>Sub-Buttons:</b> {subs}\n\n"
        f"Add buttons inside this sub-menu, then click <b>✅ Done Sub-Menu</b>:"
    )


@bot.click("step:custom_cmd")
def on_add_custom_cmd(call):
    uid = call.from_user.id
    if uid not in drafts:
        bot.answer_callback_query(call.id, "Session expired. Send /create.", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    sent = bot.send_message(
        call.message.chat.id,
        "➕ <b>Add Custom Command</b>\nSend the command name (e.g. <code>login</code> or <code>about</code>) or /cancel:",
    )

    def _get_cmd_name(m, ctx):
        ctx["cmd"] = m.text.strip().lstrip("/")
        bot.send_message(m.chat.id, f"Now send the reply text for <code>/{ctx['cmd']}</code>:")

    def _get_cmd_reply(m, ctx):
        pending_cmd[uid] = {
            "cmd": ctx["cmd"],
            "reply": m.text,
            "cols": 2,
            "buttons": [],
            "protect": False,
            "auto_delete": 0,
            "role": "all",
            "forward_admin": False,
        }
        bot.send_message(
            m.chat.id,
            _cmd_options_text(uid),
            reply_markup=_cmd_options_kb(uid),
        )

    bot.ask(sent, [_get_cmd_name, _get_cmd_reply])


@bot.click("cmd_ikb:add")
def on_cmd_add_btn(call):
    uid = call.from_user.id
    if uid not in pending_cmd:
        bot.answer_callback_query(call.id, "Session expired.", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    sent = bot.send_message(
        call.message.chat.id,
        "🔘 <b>New Inline Button</b>\nSend the <b>Button Text</b> (e.g. <code>Login 🔐</code> or <code>College 🎓</code>):",
    )

    def _get_btn_text(m, ctx):
        pending_btn[uid] = {
            "text": m.text.strip(),
            "type": "alert",
            "target": "",
            "input_mode": "step",
            "fields": ["ID", "Password"],
            "sub_buttons": [],
            "sub_cols": 2,
            "in_submenu": False,
        }
        kb = ikb([
            [("🌐 URL Redirect", "btype:url"), ("💬 Popup Alert", "btype:alert")],
            [("📂 Nested Sub-Menu", "btype:submenu"), ("📝 Input Form (ID/Pass)", "btype:input")],
        ])
        bot.send_message(m.chat.id, f"Choose action for button <b>{m.text.strip()}</b>:", reply_markup=kb)

    bot.ask(sent, [_get_btn_text])


@bot.click("btype:")
def on_btn_type(call):
    uid = call.from_user.id
    if uid not in pending_btn or uid not in pending_cmd:
        bot.answer_callback_query(call.id, "Session expired.", show_alert=True)
        return

    btype = call.data.split(":")[1]
    b = pending_btn[uid]
    b["type"] = btype
    bot.answer_callback_query(call.id)

    if btype in ("url", "alert"):
        prompt = "🌐 Send the <b>URL</b> (e.g. <code>https://google.com</code>):" if btype == "url" else "💬 Send the <b>popup alert text</b>:"
        sent = bot.send_message(call.message.chat.id, prompt)

        def _save_simple(m, ctx):
            b["target"] = m.text.strip()
            _commit_button(uid, m.chat.id)

        bot.ask(sent, [_save_simple])

    elif btype == "submenu":
        bot.edit_message_text(
            _submenu_text(uid),
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=_submenu_kb(uid),
        )

    elif btype == "input":
        kb = ikb([
            [("🔢 Step-by-Step (ID → Password)", "inp:step")],
            [("⭐ Single-Line (id*pass)", "inp:star")],
            [("✍️ Custom Fields (comma-separated)", "inp:custom")],
        ])
        bot.edit_message_text(
            f"📝 <b>Input Style for <code>{b['text']}</code></b>\nChoose how the user enters data (forwarded to Admin):",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=kb,
        )


@bot.click("inp:")
def on_input_mode(call):
    uid = call.from_user.id
    if uid not in pending_btn or uid not in pending_cmd:
        bot.answer_callback_query(call.id, "Session expired.", show_alert=True)
        return

    mode = call.data.split(":")[1]
    b = pending_btn[uid]
    bot.answer_callback_query(call.id)

    if mode == "step":
        b["input_mode"] = "step"
        b["fields"] = ["ID", "Password"]
        _commit_button(uid, call.message.chat.id)
    elif mode == "star":
        b["input_mode"] = "star"
        b["fields"] = ["ID", "Password"]
        _commit_button(uid, call.message.chat.id)
    elif mode == "custom":
        sent = bot.send_message(
            call.message.chat.id,
            "✍️ Send your <b>field names</b> separated by commas\n"
            "(e.g. <code>Name, Roll Number, Phone</code>):",
        )

        def _get_fields(m, ctx):
            fields = [x.strip() for x in m.text.split(",") if x.strip()]
            b["input_mode"] = "step"
            b["fields"] = fields or ["Details"]
            _commit_button(uid, m.chat.id)

        bot.ask(sent, [_get_fields])


def _commit_button(uid: int, chat_id: int):
    b = pending_btn[uid]
    if b.get("in_submenu"):
        sub_item = b.pop("_active_sub")
        b["sub_buttons"].append(sub_item)
        b["in_submenu"] = False
        bot.send_message(chat_id, "✅ Sub-button added!\n\n" + _submenu_text(uid), reply_markup=_submenu_kb(uid))
    else:
        btn_obj = pending_btn.pop(uid)
        pending_cmd[uid]["buttons"].append(btn_obj)
        bot.send_message(chat_id, f"✅ Added button <b>{btn_obj['text']}</b>!\n\n" + _cmd_options_text(uid), reply_markup=_cmd_options_kb(uid))


@bot.click("sub_btn:")
def on_submenu_action(call):
    uid = call.from_user.id
    if uid not in pending_btn or uid not in pending_cmd:
        bot.answer_callback_query(call.id, "Session expired.", show_alert=True)
        return

    act = call.data.split(":")[1]
    b = pending_btn[uid]

    if act == "cols":
        cycle = {1: 2, 2: 3, 3: 1}
        b["sub_cols"] = cycle.get(b.get("sub_cols", 2), 2)
        bot.answer_callback_query(call.id)
        bot.edit_message_text(
            _submenu_text(uid),
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=_submenu_kb(uid),
        )
    elif act == "done":
        btn_obj = pending_btn.pop(uid)
        pending_cmd[uid]["buttons"].append(btn_obj)
        bot.answer_callback_query(call.id, "Sub-menu saved!")
        bot.edit_message_text(
            f"✅ Added nested sub-menu <b>{btn_obj['text']}</b>!\n\n" + _cmd_options_text(uid),
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=_cmd_options_kb(uid),
        )
    elif act == "add":
        bot.answer_callback_query(call.id)
        sent = bot.send_message(call.message.chat.id, "➕ Send <b>Sub-Button Text</b>:")

        def _get_sub_text(m, ctx):
            b["in_submenu"] = True
            b["_active_sub"] = {"text": m.text.strip(), "type": "alert", "target": "", "input_mode": "step", "fields": ["ID", "Password"]}
            kb = ikb([
                [("🌐 URL Redirect", "sub_type:url"), ("💬 Popup Alert", "sub_type:alert")],
                [("🔢 Step Form (ID → Pass)", "sub_type:step"), ("⭐ Single-Line (id*pass)", "sub_type:star")],
            ])
            bot.send_message(m.chat.id, f"Choose action for sub-button <b>{m.text.strip()}</b>:", reply_markup=kb)

        bot.ask(sent, [_get_sub_text])


@bot.click("sub_type:")
def on_sub_type(call):
    uid = call.from_user.id
    if uid not in pending_btn or "_active_sub" not in pending_btn[uid]:
        bot.answer_callback_query(call.id, "Session expired.", show_alert=True)
        return
    st = call.data.split(":")[1]
    b = pending_btn[uid]
    sub = b["_active_sub"]
    bot.answer_callback_query(call.id)

    if st in ("url", "alert"):
        sub["type"] = st
        prompt = "🌐 Send the <b>URL</b>:" if st == "url" else "💬 Send the <b>popup alert text</b>:"
        sent = bot.send_message(call.message.chat.id, prompt)

        def _save_sub(m, ctx):
            sub["target"] = m.text.strip()
            _commit_button(uid, m.chat.id)

        bot.ask(sent, [_save_sub])
    else:
        sub["type"] = "input"
        sub["input_mode"] = st
        sub["fields"] = ["ID", "Password"]
        _commit_button(uid, call.message.chat.id)


@bot.click("cmd_opt:")
def on_cmd_option(call):
    uid = call.from_user.id
    if uid not in pending_cmd or uid not in drafts:
        bot.answer_callback_query(call.id, "Session expired.", show_alert=True)
        return

    opt = call.data.split(":")[1]
    c = pending_cmd[uid]

    if opt == "cols":
        cycle = {1: 2, 2: 3, 3: 1}
        c["cols"] = cycle.get(c.get("cols", 2), 2)
    elif opt == "preview":
        btns = c.get("buttons", [])
        cols = c.get("cols", 2)
        if not btns:
            bot.answer_callback_query(call.id, "Add at least 1 button first to preview!", show_alert=True)
            return
        preview_kb = ikb([(b["text"], f"noop_{i}") for i, b in enumerate(btns)], cols=cols)
        bot.answer_callback_query(call.id)
        bot.send_message(
            call.message.chat.id,
            f"👁️ <b>Preview of <code>/{c['cmd']}</code>:</b>\n\n{c['reply']}",
            reply_markup=preview_kb,
        )
        return
    elif opt == "protect":
        c["protect"] = not c.get("protect", False)
    elif opt == "autodel":
        cycle = {0: 10, 10: 30, 30: 0}
        c["auto_delete"] = cycle.get(c.get("auto_delete", 0), 0)
    elif opt == "role":
        cycle = {"all": "auth", "auth": "admin", "admin": "all"}
        c["role"] = cycle.get(c.get("role", "all"), "all")
    elif opt == "fwd":
        c["forward_admin"] = not c.get("forward_admin", False)
    elif opt == "cancel":
        pending_cmd.pop(uid, None)
        pending_btn.pop(uid, None)
        bot.answer_callback_query(call.id, "Cancelled command.")
        bot.edit_message_text(
            _features_text(uid),
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=_features_keyboard(uid),
        )
        return
    elif opt == "save":
        cmd_obj = pending_cmd.pop(uid)
        pending_btn.pop(uid, None)
        drafts[uid]["custom_cmds"].append(cmd_obj)
        bot.answer_callback_query(call.id, f"Saved /{cmd_obj['cmd']}!")
        bot.edit_message_text(
            f"✅ Saved <code>/{cmd_obj['cmd']}</code> ({len(cmd_obj['buttons'])} buttons | {cmd_obj.get('cols', 2)}/row | Role: <b>{cmd_obj['role']}</b>)\n\n"
            + _features_text(uid),
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=_features_keyboard(uid),
        )
        return

    bot.answer_callback_query(call.id)
    bot.edit_message_text(
        _cmd_options_text(uid),
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=_cmd_options_kb(uid),
    )


# --- Step 4: Collect Bot Details ---
@bot.click("step:details")
def on_step_details(call):
    uid = call.from_user.id
    if uid not in drafts:
        bot.answer_callback_query(call.id, "Session expired. Send /create.", show_alert=True)
        return

    bot.answer_callback_query(call.id)
    sent = bot.send_message(
        call.message.chat.id,
        "📝 <b>Step 4: Bot Details</b>\n\n"
        "1️⃣ Enter your <b>Bot / Project Name</b> (e.g. <code>MyShopBot</code>):\n"
        "(Send /cancel anytime to abort)",
    )

    def _ask_token(m, ctx):
        drafts[uid]["bot_name"] = m.text.strip()
        bot.send_message(
            m.chat.id,
            "2️⃣ Enter your <b>BOT_TOKEN</b> from @BotFather\n"
            "(or type <code>skip</code> to use a placeholder in <code>.env</code>):",
        )

    def _ask_admin(m, ctx):
        val = m.text.strip()
        drafts[uid]["bot_token"] = "" if val.lower() == "skip" else val
        bot.send_message(
            m.chat.id,
            f"3️⃣ Enter <b>Admin User ID(s)</b> (comma-separated)\n"
            f"or type <code>me</code> to use your ID (<code>{uid}</code>):",
        )

    def _after_admin(m, ctx):
        val = m.text.strip()
        drafts[uid]["admin_ids"] = str(uid) if val.lower() == "me" else val

        fw = drafts[uid]["framework"]
        feats = drafts[uid]["features"]
        extra_prompts = []

        if fw == "pyrogram":
            extra_prompts.append(("api_id", "Enter Pyrogram <b>API_ID</b> (or <code>skip</code>):"))
            extra_prompts.append(("api_hash", "Enter Pyrogram <b>API_HASH</b> (or <code>skip</code>):"))
        if "mongo" in feats:
            extra_prompts.append(("mongo_uri", "Enter <b>MONGO_URI</b> (or <code>skip</code>):"))
        if "force_join" in feats:
            extra_prompts.append(("force_channel", "Enter <b>Force Join Channel</b> username like <code>@mychannel</code> (or <code>skip</code>):"))
        if "pdf_vault" in feats:
            extra_prompts.append(("pdf_channel", "Enter <b>PDF Vault Channel</b> username like <code>@my_pdf_vault</code> (or <code>skip</code>):"))

        if not extra_prompts:
            _show_summary(m)
            return

        _run_extra_prompts(m.chat.id, extra_prompts)
        return False

    def _run_extra_prompts(chat_id, prompts):
        field, text = prompts[0]
        remaining = prompts[1:]
        s = bot.send_message(chat_id, f"🔹 {text}")

        def _capture(msg, ctx):
            val = msg.text.strip()
            drafts[uid][field] = "" if val.lower() == "skip" else val
            if remaining:
                _run_extra_prompts(msg.chat.id, remaining)
                return False
            _show_summary(msg)

        bot.ask(s, [_capture])

    def _show_summary(m):
        d = drafts[uid]
        feat_names = ", ".join(d["features"]) or "Basic"
        cmd_previews = "\n".join(_format_cmd_preview(c) for c in d.get("custom_cmds", []))
        cmd_block = f"\n<b>Commands &amp; Keyboards:</b>\n{cmd_previews}\n" if cmd_previews else ""
        kb = ikb([
            [("📦 Generate & Download ZIP", "build:zip")],
            [("❌ Cancel", "build:cancel")],
        ])
        bot.send_message(
            m.chat.id,
            f"✅ <b>Ready to Build!</b>\n\n"
            f"• <b>Project:</b> <code>{sanitize_name(d['bot_name'])}</code>\n"
            f"• <b>Framework:</b> {FRAMEWORKS[d['framework']]['title']}\n"
            f"• <b>Hosting:</b> {DEPLOY_MODES[d['deploy_mode']]['title']}\n"
            f"• <b>Features:</b> {feat_names}\n"
            f"• <b>Admin IDs:</b> <code>{d['admin_ids']}</code>\n"
            f"{cmd_block}\n"
            f"Click below to generate your complete bot package:",
            reply_markup=kb,
        )

    bot.ask(sent, [_ask_token, _ask_admin, _after_admin])


# --- Step 5: Generate & Send ZIP ---
@bot.click("build:zip")
def on_build_zip(call):
    uid = call.from_user.id
    if uid not in drafts:
        bot.answer_callback_query(call.id, "Session expired. Send /create.", show_alert=True)
        return

    bot.answer_callback_query(call.id, "⚙️ Generating your bot ZIP...")
    cfg = drafts.pop(uid)
    zip_buf = generate_bot_zip(cfg)

    bot.send_document(
        call.message.chat.id,
        zip_buf,
        caption=(
            f"🎉 <b>Your Bot Package is Ready!</b>\n\n"
            f"<b>Included files:</b>\n"
            f"• <code>main.py</code> &amp; <code>requirements.txt</code>\n"
            f"• <code>Dockerfile</code> &amp; <code>docker-compose.yml</code>\n"
            f"• <code>Procfile</code> &amp; <code>runtime.txt</code> (Heroku)\n"
            f"• <code>render.yaml</code> (Render Blueprint)\n"
            f"• <code>.env</code> &amp; <code>README.md</code>"
        ),
    )


@bot.click("build:cancel")
def on_build_cancel(call):
    drafts.pop(call.from_user.id, None)
    pending_cmd.pop(call.from_user.id, None)
    bot.answer_callback_query(call.id, "Cancelled.")
    bot.edit_message_text(
        "❌ Bot creation cancelled.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
    )


if __name__ == "__main__":
    print("🤖 Syncing Bot Builder menu...")
    try:
        bot.sync_menu()
    except Exception as e:
        print(f"Notice: {e}")
    print("🚀 Bot Builder is live!")
    bot.infinity_polling()
