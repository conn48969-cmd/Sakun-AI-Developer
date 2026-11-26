
import os
import logging
import requests
import telebot

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing")

if not OPENROUTER_KEY:
    raise RuntimeError("OPENROUTER_API_KEY is missing")

bot = telebot.TeleBot(TOKEN)

SYSTEM_PROMPT = """
أنت SAKUN AI، مساعد عربي متخصص في البرمجة وتطوير التطبيقات والألعاب.
اشرح للمستخدم خطوة بخطوة وبأسلوب بسيط.
اكتب الأكواد كاملة عند الطلب، وساعد في إصلاح الأخطاء.
لا تدّعِ أنك أنشأت APK أو شغّلت كوداً إلا إذا حدث ذلك فعلاً.
"""

def ask_ai(question):
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": "openrouter/free",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question}
            ]
        },
        timeout=90
    )

    if not response.ok:
        logging.error("OpenRouter HTTP error: %s", response.status_code)
        raise RuntimeError("OpenRouter request failed")

    data = response.json()
    return data["choices"][0]["message"]["content"]

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "مرحباً بك في SAKUN AI 🤖\n"
        "أنا مساعدك في البرمجة وصناعة التطبيقات والألعاب.\n"
        "أرسل سؤالك لنبدأ!"
    )

@bot.message_handler(content_types=["text"])
def chat(message):
    try:
        bot.send_chat_action(message.chat.id, "typing")
        answer = ask_ai(message.text)

        if not answer:
            answer = "لم يصلني رد واضح، جرّب مرة أخرى."

        for i in range(0, len(answer), 3500):
            bot.send_message(message.chat.id, answer[i:i + 3500])

    except Exception:
        logging.exception("AI request failed")
        bot.reply_to(
            message,
            "تعذر الحصول على رد من الذكاء الاصطناعي. "
            "قد يكون النموذج مشغولاً أو وصلت للحد المجاني. حاول لاحقاً."
        )

if __name__ == "__main__":
    logging.info("SAKUN AI is starting...")
    bot.infinity_polling(skip_pending=True)
