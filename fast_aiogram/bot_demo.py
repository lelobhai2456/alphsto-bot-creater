"""
bot_demo.py - Complete runnable Aiogram 3 bot using fast_aiogram.
"""
from fast_aiogram import FastAioBot, ikb, menu

TOKEN = "YOUR_BOT_TOKEN_HERE"
ADMIN_IDS = [123456789]

bot = FastAioBot(token=TOKEN, admin_ids=ADMIN_IDS)


# 1. Start Command with Role Checks
@bot.cmd("start", doc="Start bot and view menu")
async def on_start(msg):
    uid = msg.from_user.id
    role = bot.role(uid)

    if role == "admin":
        kb = menu([["🔒 Secret Content", "📊 Admin Panel"]])
        await msg.answer("👑 <b>Welcome Boss!</b> (Admin)", reply_markup=kb)
    elif role == "auth":
        kb = menu([["🔒 Secret Content", "💬 Feedback"]])
        await msg.answer("✅ <b>Welcome Member!</b>", reply_markup=kb)
    else:
        req_kb = ikb([[("🙋 Request Access", f"req_access:{uid}")]])
        await msg.answer("🔒 <b>Access Restricted.</b> Request approval:", reply_markup=req_kb)


# 2. Guest requests access -> Admin receives Approve / Reject buttons
@bot.click("req_access:")
async def on_request(call):
    uid = call.data.split(":")[1]
    await call.answer("Request submitted to Admin!")
    approval_kb = ikb([
        [("✅ Approve", f"approve:{uid}"), ("❌ Reject", f"reject:{uid}")]
    ])
    await bot.alert_admin(
        f"🔔 <b>New Access Request</b>\nUser: {call.from_user.first_name} (ID: <code>{uid}</code>)",
        menu=approval_kb
    )


# 3. Admin Approvals
@bot.click("approve:")
@bot.admin(error="⛔ Only Admins can approve.")
async def on_approve(call):
    uid = int(call.data.split(":")[1])
    bot.add_auth(uid)
    await call.answer(f"Approved user {uid}!")
    await call.message.edit_text(f"✅ User <code>{uid}</code> is now Authorized.")
    try:
        await bot.send_message(uid, "🎉 <b>Access Approved!</b> Send /start to access the bot.")
    except Exception:
        pass


# 4. Protected Content (Anti-screenshot & forward)
@bot.text("🔒 Secret Content")
@bot.auth(error="🔒 You must be an authorized member!")
async def on_secret(msg):
    await bot.send_safe(msg.chat.id, "🛡️ <b>CONFIDENTIAL:</b> Screenshots and forwarding are blocked.")


# 5. Inline Keyboards with Auto-Redirect
@bot.cmd("links", doc="Open web links")
async def on_links(msg):
    kb = ikb([
        [("Google 🌐", "https://google.com"), ("Channel 📢", "https://t.me/telegram")]
    ])
    await msg.answer("Useful links:", reply_markup=kb)


# 6. Auto-Deleting Message
@bot.cmd("temp", doc="Self-destructing message")
async def on_temp(msg):
    await bot.send_temp(msg.chat.id, "💣 This message disappears in 5 seconds!", sec=5)


if __name__ == "__main__":
    print("🚀 FastAioBot is running...")
    bot.run()
