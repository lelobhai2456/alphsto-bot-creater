"""
nested_bot.py - Nested Inline Keyboard Bot with Step Inputs and Admin Forwarding.
Built with fasttg.
"""
from fasttg import FastBot, ikb

# Configure your Token and Admin numeric ID
TOKEN = "8648651256:AAFzJDOZzr564bMB3zmnSAZVdJWLRnd27z0"
ADMIN_IDS = [2102848220]  # Your Telegram User ID

bot = FastBot(token=TOKEN, admin_ids=ADMIN_IDS)


# =====================================================================
# LEVEL 1: MAIN MENU (/start)
# =====================================================================
def get_main_menu():
    return ikb([
        [("🎓 College", "menu:college")],
        [("🏫 School", "menu:school"), ("🏛️ University", "menu:university")]
    ])

@bot.cmd("start", doc="Start and open main menu")
def on_start(msg):
    bot.send_message(
        msg.chat.id,
        "👋 <b>Welcome!</b>\nPlease choose an institution category:",
        reply_markup=get_main_menu()
    )


# Handle clicking "Back to Main Menu"
@bot.click("menu:main")
def back_to_main(call):
    bot.edit_message_text(
        "👋 <b>Welcome!</b>\nPlease choose an institution category:",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=get_main_menu()
    )
    bot.answer_callback_query(call.id)


# =====================================================================
# LEVEL 2: COLLEGE SUB-MENU
# =====================================================================
def get_college_menu():
    return ikb([
        [("🏫 Choose by College Name", "col:names")],
        [("🔢 Enter by College Code", "col:code")],
        [("⬅️ Back to Main Menu", "menu:main")]
    ])

@bot.click("menu:college")
def on_college_click(call):
    # Edit the message smoothly to show the College sub-menu
    bot.edit_message_text(
        "🎓 <b>College Selected</b>\nHow would you like to proceed?",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=get_college_menu()
    )
    bot.answer_callback_query(call.id)


# Other top-level placeholders
@bot.click("menu:school")
def on_school_click(call):
    kb = ikb([[("⬅️ Back", "menu:main")]])
    bot.edit_message_text("🏫 <b>School section</b> is under maintenance.", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=kb)
    bot.answer_callback_query(call.id)

@bot.click("menu:university")
def on_university_click(call):
    kb = ikb([[("⬅️ Back", "menu:main")]])
    bot.edit_message_text("🏛️ <b>University section</b> is under maintenance.", chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=kb)
    bot.answer_callback_query(call.id)


# =====================================================================
# LEVEL 3A: MULTIPLE COLLEGE NAMES
# =====================================================================
@bot.click("col:names")
def on_college_names(call):
    # List of colleges as inline buttons
    colleges = ikb([
        [("🏛️ Harvard College", "pick_col:Harvard College")],
        [("🏛️ MIT College", "pick_col:MIT College")],
        [("🏛️ Stanford College", "pick_col:Stanford College")],
        [("🏛️ Oxford College", "pick_col:Oxford College")],
        [("⬅️ Back", "menu:college")]
    ])

    bot.edit_message_text(
        "📋 <b>Select your College:</b>",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        reply_markup=colleges
    )
    bot.answer_callback_query(call.id)


# User picked a specific college -> prompt for data entry
@bot.click("pick_col:")
def on_pick_college(call):
    selected_college = call.data.split(":")[1]
    bot.answer_callback_query(call.id, f"Selected: {selected_college}")

    sent = bot.send_message(
        call.message.chat.id,
        f"✅ <b>You selected:</b> <code>{selected_college}</code>\n\n"
        f"📝 <b>Now please enter your details</b> (e.g., your Roll Number or Message):\n"
        f"(Type /cancel to abort)"
    )

    # Next step: capture data & forward to admin
    def receive_details(user_msg, ctx):
        user_data = user_msg.text
        # Forward to admin automatically with all info
        bot.alert_admin(
            f"📥 <b>NEW SUBMISSION RECEIVED</b>\n"
            f"• <b>Institution:</b> College\n"
            f"• <b>Selection:</b> {selected_college}\n"
            f"• <b>User:</b> {user_msg.from_user.first_name} (@{user_msg.from_user.username or 'N/A'})\n"
            f"• <b>User ID:</b> <code>{user_msg.from_user.id}</code>\n"
            f"• <b>Details/Data:</b> {user_data}"
        )
        # Also forward the exact message
        bot.to_admin(user_msg, note=f"Selected College: {selected_college}")

        # Confirm to user
        bot.send_message(
            user_msg.chat.id,
            f"🎉 <b>Thank you!</b> Your details for <b>{selected_college}</b> have been forwarded to the Admin team."
        )

    bot.ask(sent, [receive_details])


# =====================================================================
# LEVEL 3B: ENTER BY COLLEGE CODE
# =====================================================================
@bot.click("col:code")
def on_college_code(call):
    bot.answer_callback_query(call.id)
    sent = bot.send_message(
        call.message.chat.id,
        "🔢 <b>Enter College Code:</b>\nPlease type your College Code or ID (or /cancel):"
    )

    def receive_code(user_msg, ctx):
        code = user_msg.text
        # Forward to admin
        bot.alert_admin(
            f"📥 <b>NEW CODE SUBMISSION</b>\n"
            f"• <b>Type:</b> College Code\n"
            f"• <b>Code Entered:</b> <code>{code}</code>\n"
            f"• <b>User:</b> {user_msg.from_user.first_name} (@{user_msg.from_user.username or 'N/A'})\n"
            f"• <b>User ID:</b> <code>{user_msg.from_user.id}</code>"
        )
        bot.to_admin(user_msg, note=f"College Code Entered: {code}")

        bot.send_message(
            user_msg.chat.id,
            f"✅ <b>Received!</b> College Code <code>{code}</code> forwarded to Admin."
        )

    bot.ask(sent, [receive_code])


# =====================================================================
# RUN BOT
# =====================================================================
if __name__ == "__main__":
    print("🚀 Nested Bot is running...")
    bot.sync_menu()
    bot.infinity_polling()
