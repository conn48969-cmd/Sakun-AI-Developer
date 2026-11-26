
import os
import telebot
from google import genai

TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

if not TOKEN or not GEMINI_KEY:
    raise ValueError("Missing API keys")

bot = telebot.TeleBot(TOKEN)
client = genai.Client(api_key=GEMINI_KEY)

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "أهلاً بك في Sakun AI Developer 🤖")

@bot.message_handler(func=lambda message: bool(message.text))
def ai_reply(message):
    try:
        bot.send_chat_action(message.chat.id, "typing")
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=message.text
        )
        bot.reply_to(message, response.text or "لم يصل رد نصي.")
    except Exception as e:
        print("Gemini error:", repr(e))
        bot.reply_to(message, "تعذر الاتصال بالذكاء الاصطناعي. راجع سجل التشغيل.")

bot.infinity_polling()
