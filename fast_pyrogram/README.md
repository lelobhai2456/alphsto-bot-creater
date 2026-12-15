# ⚡ fast_pyrogram - Rapid Pyrogram Framework

High-speed wrapper for **Pyrogram (MTProto)** with 1-line keyboards, declarative roles, protected content, and 0-boilerplate polling.

---

## 🚀 Quick Start

```python
from fast_pyrogram import FastPyroBot, ikb, menu

bot = FastPyroBot(
    name="my_bot",
    api_id=1234567,
    api_hash="YOUR_API_HASH",
    bot_token="YOUR_BOT_TOKEN",
    admin_ids=[123456789]
)

# 1. Start Command with Role Check
@bot.cmd("start", doc="Start bot")
async def on_start(client, msg):
    if bot.is_admin(msg.from_user.id):
        await msg.reply_text("👑 Welcome Boss!", reply_markup=menu([["Admin Panel"]]))
    elif bot.is_auth(msg.from_user.id):
        await msg.reply_text("✅ Welcome Member!", reply_markup=menu([["Protected Files"]]))
    else:
        req = ikb([[("🙋 Request Access", f"req:{msg.from_user.id}")]])
        await msg.reply_text("🔒 Unauthorized. Request approval:", reply_markup=req)

# 2. Protected Content (Stops screenshot, forward, save)
@bot.cmd("secret")
@bot.auth(error="🔒 Authorized members only!")
async def on_secret(client, msg):
    await bot.send_safe(msg.chat.id, "🛡️ Confidential content!")

# 3. Auto-Deleting Message
@bot.cmd("temp")
async def on_temp(client, msg):
    await bot.send_temp(msg.chat.id, "💣 Disappears in 5s!", sec=5)

if __name__ == "__main__":
    bot.run() # Starts polling instantly!
```
