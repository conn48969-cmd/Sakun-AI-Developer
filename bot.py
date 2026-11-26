
import os
import telebot
from google import genai

TOKEN = os.getenv("BOT_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_API_KEY")

if not TOKEN or not GEMINI_KEY:
    raise RuntimeError("Missing bot or Gemini secret")

bot = telebot.TeleBot(TOKEN)
client = genai.Client(api_key=GEMINI_KEY)

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "مرحباً بك في Sakun AI Developer 🤖\n"
        "أرسل طلبك البرمجي وسأساعدك."
    )

@bot.message_handler(func=lambda m: bool(m.text))
def reply(message):
    try:
        bot.send_chat_action(message.chat.id, "typing")
        result = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=message.text
        )
        answer = result.text or "لم يصل رد نصي."
        for i in range(0, len(answer), 4000):
            bot.send_message(message.chat.id, answer[i:i+4000])
    except Exception as error:
        print("GEMINI_ERROR:", repr(error))
        bot.reply_to(
            message,
            "حدث خطأ في الذكاء الاصطناعي. راجع سجل التشغيل."
        )

bot.infinity_polling()
