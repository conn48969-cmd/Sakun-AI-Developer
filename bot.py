

import os
import telebot
import google.generativeai as genai

TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

bot = telebot.TeleBot(TOKEN)

genai.configure(api_key=GEMINI_KEY)
model = genai.GenerativeModel("gemini-2.0-flash")

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "مرحباً بك في Sakun AI Developer 🤖\n"
        "أنا مساعدك في البرمجة وإنشاء التطبيقات والألعاب.\n"
        "أرسل لي ما تريد برمجته."
    )

@bot.message_handler(func=lambda message: True)
def ai_reply(message):
    try:
        response = model.generate_content(message.text)
        bot.reply_to(message, response.text)
    except Exception:
        bot.reply_to(message, "حدث خطأ، حاول مرة أخرى.")

bot.infinity_polling()
