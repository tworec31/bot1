import asyncio
import logging
import time
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from search import search_all_sites

BOT_TOKEN = "Вставити сюди токен"

logging.basicConfig(format="%(asctime)s - %(levelname)s - %(message)s", level=logging.INFO)
logger = logging.getLogger(__name__)

cache: dict = {}
CACHE_TTL = 30 * 60

waiting_for_book: set = set()

NUMBER_EMOJIS = [
    "1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣",
    "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"
]


def get_main_keyboard():
    keyboard = [[KeyboardButton("🔍 Знайти книгу")]]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=False)


def get_cached(query: str):
    key = query.lower().strip()
    if key in cache:
        entry = cache[key]
        if time.time() - entry["time"] < CACHE_TTL:
            return entry["results"]
        else:
            del cache[key]
    return None


def set_cache(query: str, results: list):
    key = query.lower().strip()
    cache[key] = {"results": results, "time": time.time()}
    if len(cache) > 100:
        oldest = min(cache.keys(), key=lambda k: cache[k]["time"])
        del cache[oldest]


def format_results(query: str, results: list) -> str:
    lines = [f"📚 *{query}*\n"]

    if not results:
        return f"😔 Нічого не знайдено по запиту *{query}*\n\nСпробуй іншу назву або перевір правопис."

    lines.append("🏪 *Книгарні:*")
    for i, item in enumerate(results):
        price = item.get("price", "?")
        source = item.get("source", "")
        url = item.get("url", "")
        emoji = NUMBER_EMOJIS[i] if i < len(NUMBER_EMOJIS) else f"{i+1}."
        lines.append(f"{emoji} *{price} грн* — [{source}]({url})")

    return "\n".join(lines)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📚 *Привіт! Я шукаю найдешевші книги на українських сайтах.*\n\n"
        "Натисни кнопку нижче або просто напиши назву книги 👇",
        parse_mode="Markdown",
        reply_markup=get_main_keyboard()
    )


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    chat_id = update.effective_chat.id

    if text == "🔍 Знайти книгу":
        waiting_for_book.add(chat_id)
        await update.message.reply_text(
            "✍️ Напиши назву книги:",
            reply_markup=get_main_keyboard()
        )
        return

    if len(text) < 2:
        await update.message.reply_text("Напиши назву книги 😊")
        return

    waiting_for_book.discard(chat_id)
    start_time = time.time()

    cached = get_cached(text)
    if cached is not None:
        msg = format_results(text, cached)
        await update.message.reply_text(msg, parse_mode="Markdown", disable_web_page_preview=True)
        logger.info(f"Кеш: '{text}' → {len(cached)} результатів")
        return

    status_msg = await update.message.reply_text(
        f"🔍 Шукаю: *{text}*\n⏳ Збираю ціни...",
        parse_mode="Markdown"
    )

    try:
        results = await search_all_sites(text)
    except Exception as e:
        logger.error(f"Search error: {e}")
        results = []

    if results:
        set_cache(text, results)

    await status_msg.delete()

    msg = format_results(text, results)
    await update.message.reply_text(
        msg,
        parse_mode="Markdown",
        disable_web_page_preview=True,
        reply_markup=get_main_keyboard()
    )


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("✅ Бот запущено!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
