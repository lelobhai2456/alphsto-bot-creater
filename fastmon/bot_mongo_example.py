"""
bot_mongo_example.py - Complete example of using fastmon with Telegram Bot.
"""
from fasttg import FastBot, ikb, menu
from fastmon import FastMon

# Bot Token & Admin
TOKEN = "YOUR_BOT_TOKEN_HERE"
ADMIN_IDS = [123456789]

bot = FastBot(token=TOKEN, admin_ids=ADMIN_IDS)

# Initialize MongoDB in 1 line
db = FastMon("mongodb://localhost:27017", db_name="my_telegram_bot")


# 1. Start Command: Auto-registers user in MongoDB
@bot.cmd("start", doc="Start bot and save to database")
def on_start(msg):
    uid = msg.from_user.id
    
    # Check if user is banned in MongoDB
    if db.user.is_banned(uid):
        bot.send_message(msg.chat.id, "🚫 You are banned from using this bot.")
        return

    # Auto-save or update user in MongoDB in 1 line
    db.user.add(
        user_id=uid,
        name=msg.from_user.first_name,
        username=msg.from_user.username or "",
        role="admin" if bot.is_admin(uid) else "auth"
    )

    kb = menu([
        ["📊 My Stats", "🛒 Save Order"],
        ["📢 Broadcast (Admin)"]
    ])
    bot.send_message(msg.chat.id, f"👋 Hello {msg.from_user.first_name}! You are registered in MongoDB.", reply_markup=kb)


# 2. View user stats fetched from MongoDB
@bot.text("📊 My Stats")
def user_stats(msg):
    u = db.user.get(msg.from_user.id)
    if not u:
        bot.send_message(msg.chat.id, "Profile not found!")
        return

    text = (
        f"📋 <b>Your MongoDB Profile</b>\n"
        f"• <b>Name:</b> {u.get('name')}\n"
        f"• <b>Username:</b> @{u.get('username') or 'None'}\n"
        f"• <b>Role:</b> {u.get('role')}\n"
        f"• <b>Total Users in Bot:</b> {db.user.count()}"
    )
    bot.send_message(msg.chat.id, text)


# 3. Custom MongoDB Collection ("orders")
@bot.text("🛒 Save Order")
def save_order(msg):
    sent = bot.send_message(msg.chat.id, "What item do you want to order?")

    def get_item(user_msg, ctx):
        item_name = user_msg.text
        # Save directly to 'orders' collection in MongoDB
        order = db.col("orders").set(
            doc_id=f"ord_{user_msg.message_id}",
            user_id=user_msg.from_user.id,
            item=item_name,
            status="pending"
        )
        bot.send_message(user_msg.chat.id, f"✅ Order saved in MongoDB! ID: <code>{order['_id']}</code>")

    bot.ask(sent, [get_item])


# 4. 1-Line Broadcast using MongoDB IDs
@bot.text("📢 Broadcast (Admin)")
@bot.admin()
def broadcast_all(msg):
    # Fetch all user IDs in 1 line from MongoDB!
    all_user_ids = db.user.all_ids()
    bot.send_message(msg.chat.id, f"🚀 Broadcasting to {len(all_user_ids)} users from MongoDB...")

    stats = bot.broadcast(
        user_ids=all_user_ids,
        text="🔔 <b>Important Announcement!</b> Thank you for being a member."
    )
    bot.send_message(msg.chat.id, f"✅ Done! Sent: {stats['success']}, Blocked: {stats['blocked']}")


if __name__ == "__main__":
    print("Connecting to MongoDB...")
    if db.ping():
        print("✅ MongoDB connection successful!")
    else:
        print("⚠️ Could not ping MongoDB. Ensure mongod is running.")

    print("🚀 Bot is running...")
    bot.infinity_polling()
