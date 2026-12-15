"""
bot_demo.py - Complete runnable Pyrogram bot using fast_pyrogram.
"""
from fast_pyrogram import FastPyroBot, ikb, menu

# Get api_id & api_hash from https://my.telegram.org
API_ID = 1234567
API_HASH = "your_api_hash_here"
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
ADMIN_IDS = [123456789]

bot = FastPyroBot(
    name="demo_pyro",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
    admin_ids=ADMIN_IDS
)


# 1. Start Command
@bot.cmd("start", doc="Start bot")
async def on_start(client, msg):
    uid = msg.from_user.id
    role = bot.role(uid)

    if role == "admin":
        await msg.reply_text("👑 <b>Welcome Boss!</b> (Admin)", reply_markup=menu([["🔒 Secret Content"]]))
    elif role == "auth":
        await msg.reply_text("✅ <b>Welcome Member!</b>", reply_markup=menu([["🔒 Secret Content"]]))
    else:
        req_kb = ikb([[("🙋 Request Access", f"req_access:{uid}")]])
        await msg.reply_text("🔒 <b>Access Restricted.</b>", reply_markup=req_kb)


# 2. Access Request -> Admin gets Approve / Reject
@bot.click("req_access:")
async def on_req(client, call):
    uid = call.data.split(":")[1]
    await call.answer("Request submitted!")
    approval_kb = ikb([[("✅ Approve", f"approve:{uid}"), ("❌ Reject", f"reject:{uid}")]])
    await bot.alert_admin(
        f"🔔 <b>New Access Request</b>\nUser: {call.from_user.first_name} (ID: <code>{uid}</code>)",
        menu=approval_kb
    )


# 3. Admin Approval
@bot.click("approve:")
@bot.admin(error="⛔ Admin only.")
async def on_approve(client, call):
    uid = int(call.data.split(":")[1])
    bot.add_auth(uid)
    await call.answer(f"User {uid} approved!")
    await call.message.edit_text(f"✅ User <code>{uid}</code> is now Authorized.")
    try:
        await bot.send_message(uid, "🎉 <b>Access Approved!</b> Send /start.")
    except Exception:
        pass


# 4. Protected Content
@bot.text("🔒 Secret Content")
@bot.auth(error="🔒 Authorized members only!")
async def on_secret(client, msg):
    await bot.send_safe(msg.chat.id, "🛡️ <b>CONFIDENTIAL:</b> Screenshots and forwards are blocked.")


# 5. Auto-delete message
@bot.cmd("temp", doc="Self-destructing message")
async def on_temp(client, msg):
    await bot.send_temp(msg.chat.id, "💣 Disappears in 5s!", sec=5)


if __name__ == "__main__":
    print("🚀 FastPyroBot is running...")
    bot.run()
