import os, time, threading
import yt_dlp
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes

BOT_TOKEN = AAGBVc8AdUYsvUmW_Zx-mMM1xFGtTi_bXNo 
PUBLIC_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://onrender.com")

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

app = FastAPI()
app.mount("/files", StaticFiles(directory=DOWNLOAD_DIR), name="files")

@app.get("/")
def home():
    return {"status": "Bot is online!"}

def run_server():
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="error")

def delete_file_later(filepath, delay=1800):
    time.sleep(delay)
    if os.path.exists(filepath):
        os.remove(filepath)

user_links = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("سلام پدر جان، خوش اومدید! 🌹\nلینک ویدیو رو بفرستید:")

async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    user_links[update.effective_user.id] = url
    keyboard = [[
        InlineKeyboardButton("لینک دانلود (MP4)", callback_data="get_mp4"),
        InlineKeyboardButton("لینک خود ویدیو", callback_data="get_orig")
    ]]
    await update.message.reply_text("یکی از گزینه‌ها رو انتخاب کنید:", reply_markup=InlineKeyboardMarkup(keyboard))

async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    url = user_links.get(query.from_user.id)
    if not url:
        await query.edit_message_text("لینک پیدا نشد! دوباره بفرستید.")
        return

    if query.data == "get_orig":
        await query.edit_message_text(url)
    elif query.data == "get_mp4":
        await query.edit_message_text("در حال آماده‌سازی لینک مستقیم... لطفاً صبر کنید ⏳")
        try:
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': f'{DOWNLOAD_DIR}/%(id)s.%(ext)s',
                'noplaylist': True,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                full_path = ydl.prepare_filename(info)
                filename = os.path.basename(full_path)
                threading.Thread(target=delete_file_later, args=(full_path, 1800), daemon=True).start()
                direct_link = f"{PUBLIC_URL}/files/{filename}"
                await query.edit_message_text(f"لینک مستقیم دانلود (تا ۳۰ دقیقه فعال است):\n\n{direct_link}")
        except Exception as e:
            await query.edit_message_text(f"خطا در دریافت ویدیو:\n{str(e)}")

if __name__ == "__main__":
    threading.Thread(target=run_server, daemon=True).start()
    bot = Application.builder().token(BOT_TOKEN).build()
    bot.add_handler(CommandHandler("start", start))
    bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    bot.add_handler(CallbackQueryHandler(button_click))
    bot.run_polling()
