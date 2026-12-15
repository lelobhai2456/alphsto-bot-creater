"""
example_bot.py - Demonstrating FastBot with Roles, Protected Content, Keyboards, and Step Flows.
"""
from fasttg import FastBot, ikb, menu, btn

# Put your Telegram Bot Token and Admin numeric ID here
TOKEN = "8648651256:AAFzJDOZzr564bMB3zmnSAZVdJWLRnd27z0"
ADMINS = [2102848220]  # Replace with your Telegram ID

bot = FastBot(token=TOKEN, admin_ids=ADMINS)


# =====================================================================
# 1. PUBLIC / START COMMAND (Shows different menu based on role)
# =====================================================================
@bot.cmd("start", doc="Start the bot")
def on_start(msg):
    uid = msg.from_user.id
    user_role = bot.role(uid)

    if user_role == "admin":
        # Full admin menu
        kb = menu([
            ["🔒 Send Protected", "📋 Admin Panel"],
            ["💬 Test Conversation", "💣 Self-Destruct Test"]
        ])
        bot.send_message(msg.chat.id, "👑 <b>Welcome Boss (Admin)!</b>", reply_markup=kb)

    elif user_role == "auth":
        # Regular authorized user menu
        kb = menu([
            ["🔒 Send Protected", "💬 Test Conversation"],
            ["📩 Message Admin", "🌐 Social Links"]
        ])
        bot.send_message(msg.chat.id, "✅ <b>Welcome Member!</b> You have access to features.", reply_markup=kb)

    else:
        # Unauthorized / Guest user
        kb = ikb([
            [("🙋 Request Access", f"req_access:{uid}")]
        ])
        bot.send_message(
            msg.chat.id,
            "⚠️ <b>Access Restricted</b>\nYou are an unauthorized user. Click below to request approval:",
            reply_markup=kb
        )


# =====================================================================
# 2. GUEST REQUESTS ACCESS -> ADMIN GETS APPROVAL BUTTONS
# =====================================================================
@bot.click("req_access:")
def handle_access_request(call):
    uid = int(call.data.split(":")[1])
    bot.answer_callback_query(call.id, "Request sent to admins! Please wait.")

    # Alert admins with inline buttons to approve/reject
    approval_buttons = ikb([
        [("✅ Approve", f"approve:{uid}"), ("❌ Reject", f"reject:{uid}")]
    ])
    bot.alert_admin(
        f"🔔 <b>New Access Request</b>\nUser: {call.from_user.first_name} (ID: <code>{uid}</code>)",
        menu=approval_buttons
    )


# =====================================================================
# 3. ADMIN-ONLY COMMANDS & APPROVALS
# =====================================================================
@bot.click("approve:")
@bot.admin(error="⛔ Only admins can approve.")
def on_approve(call):
    uid = int(call.data.split(":")[1])
    bot.add_auth(uid)  # Saves to auth_users.json automatically!
    bot.answer_callback_query(call.id, f"User {uid} approved!")
    bot.send_message(call.message.chat.id, f"✅ User <code>{uid}</code> is now Authorized.")

    # Notify the user directly
    try:
        bot.send_message(uid, "🎉 <b>Congratulations!</b> Admin approved your access. Type /start.")
    except Exception:
        pass


@bot.click("reject:")
@bot.admin(error="⛔ Only admins can reject.")
def on_reject(call):
    uid = int(call.data.split(":")[1])
    bot.answer_callback_query(call.id, f"User {uid} rejected.")
    bot.send_message(call.message.chat.id, f"❌ User <code>{uid}</code> rejected.")


@bot.cmd("admin", doc="Admin control panel")
@bot.admin(error="⛔ Access denied! Admin only.")
def cmd_admin(msg):
    bot.reply_to(msg, f"📊 <b>Admin Stats:</b>\nTotal Authorized Users: {len(bot.auth_ids)}")


# =====================================================================
# 4. AUTHORIZED-ONLY FEATURE: PROTECTED CONTENT (No screenshots/forwards)
# =====================================================================
@bot.text("🔒 Send Protected")
@bot.cmd("protected", doc="Receive protected secret content")
@bot.auth(error="🔒 You must be an authorized member to view protected content!")
def cmd_secret(msg):
    bot.send_safe(
        chat_id=msg.chat.id,
        text="🛡️ <b>CONFIDENTIAL DATA</b>\nTelegram blocks screenshots, text copying, and forwarding for this message."
    )


# =====================================================================
# 5. CONVERSATION FLOW (WIZARD)
# =====================================================================
def get_name(msg, ctx):
    ctx['name'] = msg.text
    bot.send_message(msg.chat.id, f"Nice to meet you, {ctx['name']}! What is your age?")

def get_age(msg, ctx):
    ctx['age'] = msg.text
    bot.send_message(msg.chat.id, f"🎉 Profile Saved:\n• Name: {ctx['name']}\n• Age: {ctx['age']}")

@bot.text("💬 Test Conversation")
def start_dialog(msg):
    sent = bot.send_message(msg.chat.id, "Step 1: What is your name? (Send /cancel anytime)")
    bot.ask(sent, [get_name, get_age])


# =====================================================================
# 6. SELF-DESTRUCTING MESSAGE & REDIRECT BUTTONS
# =====================================================================
@bot.text("💣 Self-Destruct Test")
def auto_delete(msg):
    bot.send_temp(msg.chat.id, "⏳ This message will disappear in 5 seconds!", sec=5)


@bot.text("🌐 Social Links")
def social_links(msg):
    # Auto-redirect URLs!
    kb = ikb([
        [("Google 🌐", "https://google.com"), ("Telegram 📢", "https://t.me/telegram")]
    ])
    bot.send_message(msg.chat.id, "Official Links:", reply_markup=kb)


# =====================================================================
# START BOT
# =====================================================================
if __name__ == "__main__":
    print("🤖 Syncing menu commands with Telegram...")
    try:
        bot.sync_menu()
    except Exception as e:
        print(f"Notice: {e}")

    print("🚀 FastBot is live and listening...")
    bot.infinity_polling()
