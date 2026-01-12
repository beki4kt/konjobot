import logging
import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
)

# --- SETTINGS ---
BOT_TOKEN = "8479279037:AAEAA6KjKffYTB1ovLJoPmvEQ7e5wt1CzAo"
ADMIN_CHAT_ID = 12345678  # Change this to your ID!
SUPPORT_URL = "https://t.me/AddisSupport2" 
WITHDRAW_URL = "https://Konjobet.ct.ws"
IMAGE_FILENAME = "konjo.jpg"
MINIMUM_DEPOSIT = 300 

logging.basicConfig(format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO)

# States
MENU_STATE, DEPOSIT_TYPE, CHOOSE_METHOD, AMOUNT, CONFIRMATION = range(5)

# --- REUSABLE KEYBOARDS ---
def main_menu_keyboard():
    return ReplyKeyboardMarkup(
        [["💳 Deposit", "👤 Withdrawal"], ["❓ Contact Support"]],
        resize_keyboard=True
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    description = "💋 **Welcome to KonjoBet!**\n\nThe most attractive betting platform.\n👇 Select an option below!"
    
    inline_kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Deposit", callback_data="deposit")],
        [InlineKeyboardButton("👤 Withdrawal", url=WITHDRAW_URL)],
        [InlineKeyboardButton("❓ Contact Support", url=SUPPORT_URL)]
    ])
    
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=description,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard()
    )

    if os.path.exists(IMAGE_FILENAME):
        await context.bot.send_photo(
            chat_id=update.effective_chat.id,
            photo=open(IMAGE_FILENAME, "rb"),
            caption="🏆 **KonjoBet Dashboard**",
            parse_mode="Markdown",
            reply_markup=inline_kb
        )
    return MENU_STATE

# --- BUTTON HANDLERS ---
async def handle_withdrawal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"🏧 **Withdrawal Portal**\nCash out here: {WITHDRAW_URL}")
    return MENU_STATE

async def handle_support(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"❓ **Konjo Support**\nContact: {SUPPORT_URL}")
    return MENU_STATE

async def deposit_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if query: await query.answer()
    text = f"Choose Deposit Method\n(Minimum: {MINIMUM_DEPOSIT} ETB)"
    markup = InlineKeyboardMarkup([[InlineKeyboardButton("Manual Deposit", callback_data="manual_flow")]])
    
    if query:
        await query.edit_message_caption(caption=text, reply_markup=markup)
    else:
        await update.message.reply_text(text, reply_markup=markup)
    return DEPOSIT_TYPE

async def choose_manual_method(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    keyboard = [[InlineKeyboardButton("Telebirr", callback_data="meth_telebirr")],
                [InlineKeyboardButton("CBE (Bank)", callback_data="meth_cbe")]]
    await query.edit_message_caption(caption="Select payment provider:", reply_markup=InlineKeyboardMarkup(keyboard))
    return CHOOSE_METHOD

async def ask_amount(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    context.user_data['method'] = query.data
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"ያስገቡ (Minimum {MINIMUM_DEPOSIT} ETB):")
    return AMOUNT

async def show_payment_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        amount = int(update.message.text)
        if amount < MINIMUM_DEPOSIT:
            await update.message.reply_text(f"❌ Minimum {MINIMUM_DEPOSIT} ETB!")
            return AMOUNT
    except:
        await update.message.reply_text("❌ Numbers only!")
        return AMOUNT

    context.user_data['amount'] = amount
    method = context.user_data.get('method')
    details = "📍 **CBE Bank**\nAcc: `1000610149786`" if method == "meth_cbe" else "📍 **Telebirr**\nPhone: `0919184337`"
    
    await update.message.reply_text(
        f"{details}\nAmount: {amount} ETB\n\nSubmit payment then click Confirm.",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("✅ Confirm", callback_data="confirm")]])
    )
    return CONFIRMATION

async def complete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await context.bot.send_message(chat_id=update.effective_chat.id, text="✅ Sent! Send your receipt photo now.")
    await context.bot.send_message(ADMIN_CHAT_ID, f"🔔 **NEW DEPOSIT**\nUser: {query.from_user.first_name}\nAmount: {context.user_data.get('amount')} ETB")
    return ConversationHandler.END

def main():
    application = Application.builder().token(BOT_TOKEN).build()
    
    global_handlers = [
        MessageHandler(filters.Regex("^👤 Withdrawal$"), handle_withdrawal),
        MessageHandler(filters.Regex("^❓ Contact Support$"), handle_support),
        MessageHandler(filters.Regex("^💳 Deposit$"), deposit_entry),
    ]

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)] + global_handlers,
        states={
            MENU_STATE: [CallbackQueryHandler(deposit_entry, pattern="^deposit$")] + global_handlers,
            DEPOSIT_TYPE: [CallbackQueryHandler(choose_manual_method, pattern="^manual_flow$")] + global_handlers,
            CHOOSE_METHOD: [CallbackQueryHandler(ask_amount, pattern="^meth_")] + global_handlers,
            AMOUNT: [MessageHandler(filters.TEXT & ~filters.COMMAND, show_payment_info)] + global_handlers,
            CONFIRMATION: [CallbackQueryHandler(complete, pattern="^confirm$")] + global_handlers,
        },
        fallbacks=[CommandHandler("start", start)],
    )
    application.add_handler(conv_handler)
    application.run_polling()

if __name__ == "__main__":
    main()