import os
import sqlite3
import telebot
from telebot.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo
)

# ================= CONFIGURATION =================
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9178500351:AAHu6bDNy-aIsetXWwnIhxytgM5MVjm_O4E")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "8986108310"))
TON_WALLET_ADDRESS = os.environ.get(
    "TON_WALLET_ADDRESS",
    "UQAMMyaD1rIS1U08JQVK9H__Ctct0X4wy3gNJI1s2GmF6WfF"
)
WEB_APP_URL = os.environ.get("WEB_APP_URL", "https://your-username.github.io/epic-gift/")

REFERRAL_BONUS = 0.05
MIN_WITHDRAW = 1.0
# =================================================

bot = telebot.TeleBot(BOT_TOKEN, parse_mode="HTML")

def init_db():
    conn = sqlite3.connect("epic_gift.db", check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance REAL DEFAULT 0.0,
            total_deposited REAL DEFAULT 0.0,
            total_withdrawn REAL DEFAULT 0.0,
            invited_by INTEGER,
            referrals_count INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    return conn

db = init_db()

def get_user(user_id):
    cursor = db.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    return cursor.fetchone()

def register_user(user_id, username, invited_by=None):
    if not get_user(user_id):
        cursor = db.cursor()
        cursor.execute(
            "INSERT INTO users (user_id, username, invited_by) VALUES (?, ?, ?)",
            (user_id, username, invited_by)
        )
        if invited_by and invited_by != user_id and get_user(invited_by):
            cursor.execute(
                "UPDATE users SET balance = ROUND(balance + ?, 4), referrals_count = referrals_count + 1 WHERE user_id = ?",
                (REFERRAL_BONUS, invited_by)
            )
            try:
                bot.send_message(
                    invited_by,
                    f"🎉 <b>New Referral!</b>\nA user joined via your link. You earned <b>+{REFERRAL_BONUS} TON</b>!"
                )
            except Exception:
                pass
        db.commit()

def update_balance(user_id, amount):
    cursor = db.cursor()
    cursor.execute("UPDATE users SET balance = ROUND(balance + ?, 4) WHERE user_id = ?", (amount, user_id))
    db.commit()

def main_menu(user_id):
    markup = InlineKeyboardMarkup(row_width=2)
    play_btn = InlineKeyboardButton(
        "🚀 Play Crash Game",
        web_app=WebAppInfo(url=f"{WEB_APP_URL}?uid={user_id}")
    )
    markup.add(play_btn)
    markup.add(
        InlineKeyboardButton("💎 Deposit TON", callback_data="deposit"),
        InlineKeyboardButton("📤 Withdraw TON", callback_data="withdraw")
    )
    markup.add(
        InlineKeyboardButton("👥 Invite & Earn", callback_data="referral"),
        InlineKeyboardButton("💼 My Wallet", callback_data="wallet")
    )
    if user_id == ADMIN_ID:
        markup.add(InlineKeyboardButton("⚙️ Admin Panel", callback_data="admin_panel"))
    return markup

@bot.message_handler(commands=["start"])
def start_cmd(message):
    user_id = message.from_user.id
    username = message.from_user.username or message.from_user.first_name
    args = message.text.split()
    invited_by = int(args[1]) if len(args) > 1 and args[1].isdigit() else None

    register_user(user_id, username, invited_by)
    user = get_user(user_id)

    text = (
        f"🎁 <b>Welcome to Epic Gift!</b>\n\n"
        f"🚀 Launch the Rocket, cash out before it crashes, and multiply your <b>TON</b> balance instantly.\n\n"
        f"👤 <b>Player:</b> {message.from_user.first_name}\n"
        f"💎 <b>Balance:</b> <code>{user[2]:.4f} TON</code>"
    )
    bot.send_message(message.chat.id, text, reply_markup=main_menu(user_id))

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    user_id = call.from_user.id
    user = get_user(user_id)

    if not user:
        register_user(user_id, call.from_user.first_name)
        user = get_user(user_id)

    if call.data == "back_home":
        text = (
            f"🎁 <b>Epic Gift — Main Menu</b>\n\n"
            f"💎 <b>Available Balance:</b> <code>{user[2]:.4f} TON</code>"
        )
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=main_menu(user_id))

    elif call.data == "wallet":
        text = (
            f"💼 <b>Your Epic Gift Wallet</b>\n\n"
            f"🆔 <b>User ID:</b> <code>{user_id}</code>\n"
            f"💎 <b>Balance:</b> <code>{user[2]:.4f} TON</code>\n"
            f"📥 <b>Total Deposited:</b> <code>{user[3]:.4f} TON</code>\n"
            f"📤 <b>Total Withdrawn:</b> <code>{user[4]:.4f} TON</code>\n"
            f"👥 <b>Invited Friends:</b> <code>{user[6]}</code>"
        )
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔙 Back", callback_data="back_home"))
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif call.data == "referral":
        bot_username = bot.get_me().username
        ref_link = f"https://t.me/{bot_username}?start={user_id}"
        text = (
            f"👥 <b>Invite Friends & Earn TON</b>\n\n"
            f"Share your personal invite link and earn <b>{REFERRAL_BONUS} TON</b> instantly for every friend who joins!\n\n"
            f"🔗 <b>Your Invite Link:</b>\n<code>{ref_link}</code>"
        )
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔙 Back", callback_data="back_home"))
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif call.data == "deposit":
        text = (
            f"💎 <b>Deposit TON</b>\n\n"
            f"1️⃣ Copy the official <b>TON Wallet Address</b> below (tap to copy):\n"
            f"<code>{TON_WALLET_ADDRESS}</code>\n\n"
            f"2️⃣ Send any amount of <b>TON</b> from Tonkeeper or any TON wallet.\n"
            f"3️⃣ Click <b>I Have Sent TON</b> below and submit your transaction hash or amount."
        )
        markup = InlineKeyboardMarkup(row_width=1)
        markup.add(
            InlineKeyboardButton("✅ I Have Sent TON", callback_data="confirm_deposit"),
            InlineKeyboardButton("🔙 Back", callback_data="back_home")
        )
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif call.data == "confirm_deposit":
        msg = bot.send_message(
            call.message.chat.id,
            "📩 <b>Submit Deposit Proof:</b>\nPlease send the <b>amount of TON sent</b> along with your <b>Transaction Hash (TxID)</b> or sender wallet address:"
        )
        bot.register_next_step_handler(msg, process_deposit_proof)

    elif call.data == "withdraw":
        if user[2] < MIN_WITHDRAW:
            bot.answer_callback_query(
                call.id,
                f"❌ Minimum withdrawal is {MIN_WITHDRAW} TON!",
                show_alert=True
            )
            return
        msg = bot.send_message(
            call.message.chat.id,
            f"📤 <b>Withdraw TON</b>\n"
            f"Available Balance: <code>{user[2]:.4f} TON</code>\n\n"
            f"Please enter the <b>amount</b> and your <b>TON Wallet Address</b> (e.g., <code>2.5 UQxxxx...</code>):"
        )
        bot.register_next_step_handler(msg, process_withdraw_request)

    elif call.data == "admin_panel" and user_id == ADMIN_ID:
        cursor = db.cursor()
        cursor.execute("SELECT COUNT(*), SUM(balance) FROM users")
        stats = cursor.fetchone()
        text = (
            f"⚙️ <b>Epic Gift — Admin Panel</b>\n\n"
            f"👥 <b>Total Users:</b> <code>{stats[0]}</code>\n"
            f"💎 <b>Total User Balances:</b> <code>{stats[1] or 0:.4f} TON</code>\n\n"
            f"To add or deduct TON manually:\n<code>/add USER_ID AMOUNT</code>\n"
            f"Example: <code>/add 8986108310 2.5</code>"
        )
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🔙 Back", callback_data="back_home"))
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup)

    elif call.data.startswith("dep_ok_") and user_id == ADMIN_ID:
        _, target_id, amount = call.data.split("_")
        target_id, amount = int(target_id), float(amount)
        update_balance(target_id, amount)
        cursor = db.cursor()
        cursor.execute("UPDATE users SET total_deposited = ROUND(total_deposited + ?, 4) WHERE user_id = ?", (amount, target_id))
        db.commit()
        bot.edit_message_text(
            f"✅ Approved! Added <b>{amount} TON</b> to user <code>{target_id}</code>.",
            call.message.chat.id, call.message.message_id
        )
        bot.send_message(target_id, f"✅ <b>Deposit Confirmed!</b>\n<b>+{amount} TON</b> has been credited to your Epic Gift wallet.")

    elif call.data.startswith("dep_no_") and user_id == ADMIN_ID:
        target_id = int(call.data.split("_")[2])
        bot.edit_message_text(
            f"❌ Deposit rejected for user <code>{target_id}</code>.",
            call.message.chat.id, call.message.message_id
        )
        bot.send_message(target_id, "❌ <b>Deposit Rejected.</b> Please verify your transaction details and try again.")

def process_deposit_proof(message):
    user_id = message.from_user.id
    proof = message.text
    bot.send_message(message.chat.id, "⏳ <b>Deposit submitted!</b> Our system is verifying your TON transfer.")

    markup = InlineKeyboardMarkup(row_width=3)
    markup.add(
        InlineKeyboardButton("✅ +0.5 TON", callback_data=f"dep_ok_{user_id}_0.5"),
        InlineKeyboardButton("✅ +1 TON", callback_data=f"dep_ok_{user_id}_1.0"),
        InlineKeyboardButton("✅ +5 TON", callback_data=f"dep_ok_{user_id}_5.0"),
        InlineKeyboardButton("❌ Reject", callback_data=f"dep_no_{user_id}")
    )
    bot.send_message(
        ADMIN_ID,
        f"🔔 <b>New TON Deposit Request</b>\n\n"
        f"👤 <b>User:</b> {message.from_user.first_name} (<code>{user_id}</code>)\n"
        f"📝 <b>Details:</b>\n<code>{proof}</code>\n\n"
        f"<i>Or use /add {user_id} AMOUNT for custom values.</i>",
        reply_markup=markup
    )

def process_withdraw_request(message):
    user_id = message.from_user.id
    bot.send_message(message.chat.id, "✅ <b>Withdrawal request submitted!</b> Your TON will be sent shortly.")
    bot.send_message(
        ADMIN_ID,
        f"📤 <b>New TON Withdrawal Request</b>\n\n"
        f"👤 <b>User:</b> {message.from_user.first_name} (<code>{user_id}</code>)\n"
        f"📝 <b>Details:</b>\n<code>{message.text}</code>\n\n"
        f"To deduct balance after sending:\n<code>/add {user_id} -AMOUNT</code>"
    )

@bot.message_handler(commands=["add"])
def admin_add_balance(message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        _, target_id, amount = message.text.split()
        target_id, amount = int(target_id), float(amount)
        update_balance(target_id, amount)
        bot.reply_to(message, f"✅ Updated balance for <code>{target_id}</code> by <b>{amount:+.4f} TON</b>")
        if amount > 0:
            bot.send_message(target_id, f"💎 <b>+{amount} TON</b> has been added to your wallet!")
    except Exception:
        bot.reply_to(message, "❌ Usage:\n<code>/add 8986108310 1.5</code>")

print("Epic Gift Bot is running...")
bot.infinity_polling()
