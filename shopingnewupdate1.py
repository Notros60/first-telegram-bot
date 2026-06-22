import os
import sqlite3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = "8863718248:AAFu3MCNPNaQ56jKl3LNXEacFjf2ymylcJ8"

# --- DATABASE ---
conn = sqlite3.connect("shop.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    item TEXT
)
""")
conn.commit()


# --- START MENU ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [
        [InlineKeyboardButton("➕ Добавить", callback_data="add")],
        [InlineKeyboardButton("📋 Список", callback_data="list")],
        [InlineKeyboardButton("🗑 Удалить", callback_data="delete")]
    ]

    await update.message.reply_text(
        "Выбери действие:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# --- BUTTON HANDLER ---
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    user_id = str(query.from_user.id)

    # ➕ ADD MODE
    if query.data == "add":
        context.user_data["mode"] = "add"
        await query.message.reply_text("Напиши продукт:")

    # 📋 LIST
    elif query.data == "list":
        cur.execute("SELECT item FROM products WHERE user_id=?", (user_id,))
        items = cur.fetchall()

        if not items:
            await query.message.reply_text("Список пуст")
            return

        text = ""
        for i, item in enumerate(items, start=1):
            text += f"{i}. {item[0]}\n"

        await query.message.reply_text(text)

    # 🗑 DELETE MODE
    elif query.data == "delete":
        cur.execute("SELECT id, item FROM products WHERE user_id=?", (user_id,))
        items = cur.fetchall()

        if not items:
            await query.message.reply_text("Список пуст")
            return

        text = "Напиши номер для удаления:\n"
        for i, item in enumerate(items, start=1):
            text += f"{i}. {item[1]}\n"

        context.user_data["delete_list"] = items
        context.user_data["mode"] = "delete"

        await query.message.reply_text(text)


# --- TEXT HANDLER ---
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)
    text = update.message.text
    mode = context.user_data.get("mode")

    # ➕ ADD
    if mode == "add":
        cur.execute(
            "INSERT INTO products (user_id, item) VALUES (?, ?)",
            (user_id, text)
        )
        conn.commit()

        context.user_data["mode"] = None
        await update.message.reply_text(f"Добавлено: {text}")

    # 🗑 DELETE
    elif mode == "delete":
        try:
            index = int(text) - 1
            items = context.user_data.get("delete_list", [])

            if 0 <= index < len(items):
                item_id = items[index][0]

                cur.execute("DELETE FROM products WHERE id=?", (item_id,))
                conn.commit()

                await update.message.reply_text("Удалено")
            else:
                await update.message.reply_text("Неверный номер")

        except ValueError:
            await update.message.reply_text("Введи число")

        context.user_data["mode"] = None


# --- RUN BOT ---
app = Application.builder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

app.run_polling()
