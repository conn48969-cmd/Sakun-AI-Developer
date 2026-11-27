
import os
import re
import io
import json
import logging
import zipfile
import requests
import telebot
from pathlib import PurePosixPath

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("BOT_TOKEN")
OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")

if not TOKEN or not OPENROUTER_KEY:
    raise RuntimeError("BOT_TOKEN or OPENROUTER_API_KEY is missing")

bot = telebot.TeleBot(TOKEN)

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "openrouter/free"

SYSTEM_PROMPT = """
أنت SAKUN AI، مهندس برمجيات ومطور تطبيقات وألعاب.
تساعد المستخدم باللغة العربية وبخطوات بسيطة.
اكتب أكواد كاملة وصحيحة، ولا تدّعِ تنفيذ شيء لم تنفذه.
"""

PROJECT_PROMPT = """
أنت مولّد مشاريع برمجية.
أنشئ مشروعاً كاملاً بناءً على طلب المستخدم.
أعد النتيجة بصيغة JSON فقط، دون Markdown أو شرح خارج JSON.

الصيغة المطلوبة:
{
  "project_name": "اسم المشروع",
  "files": [
    {
      "path": "README.md",
      "content": "شرح المشروع"
    },
    {
      "path": "main.py",
      "content": "الكود الكامل"
    }
  ]
}

قواعد:
- اكتب محتوى الملفات كاملاً.
- اجعل المشروع منظماً وقابلاً للتعديل في Acode.
- أضف ملفات الإعداد والتبعيات اللازمة.
- لا تضع مسارات خارج مجلد المشروع.
- لا تتجاوز 30 ملفاً.
- لا تضع مفاتيح API أو كلمات مرور حقيقية.
"""

def ask_ai(question, system_prompt=SYSTEM_PROMPT):
    response = requests.post(
        API_URL,
        headers={
            "Authorization": f"Bearer {OPENROUTER_KEY}",
            "Content-Type": "application/json"
        },
        json={
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ]
        },
        timeout=120
    )

    if not response.ok:
        logging.error("OpenRouter error: %s", response.text[:1000])
        raise RuntimeError("AI service request failed")

    data = response.json()
    return data["choices"][0]["message"]["content"]


def safe_filename(name):
    name = re.sub(r"[^a-zA-Z0-9_-]", "_", name)
    return name[:40] or "SAKUN_PROJECT"


def make_zip(ai_text):
    # إزالة علامات Markdown إن وجدت
    ai_text = ai_text.strip()
    ai_text = re.sub(r"^```(?:json)?\s*", "", ai_text)
    ai_text = re.sub(r"\s*```$", "", ai_text)

    data = json.loads(ai_text)

    project_name = safe_filename(data.get("project_name", "SAKUN_PROJECT"))
    files = data.get("files", [])

    if not isinstance(files, list) or not files or len(files) > 30:
        raise ValueError("Invalid project files")

    memory_file = io.BytesIO()

    with zipfile.ZipFile(
        memory_file, "w", zipfile.ZIP_DEFLATED
    ) as archive:

        for item in files:
            path = item.get("path", "")
            content = item.get("content", "")

            if not isinstance(path, str) or not isinstance(content, str):
                continue

            safe_path = PurePosixPath(path)

            if (
                safe_path.is_absolute()
                or ".." in safe_path.parts
                or "\\" in path
                or not safe_path.parts
            ):
                continue

            if len(content.encode("utf-8")) > 500_000:
                continue

            archive.writestr(
                f"{project_name}/{safe_path.as_posix()}",
                content
            )

    memory_file.seek(0)
    return memory_file, project_name


@bot.message_handler(commands=["start", "help"])
def start(message):
    bot.reply_to(
        message,
        "مرحباً بك في SAKUN AI 🤖\n\n"
        "💬 أرسل سؤالك للبرمجة.\n"
        "🛠️ أنشئ مشروعاً باستخدام:\n"
        "/project وصف التطبيق أو اللعبة\n\n"
        "سأرسل ملفات المشروع ZIP لتفتحها في Acode."
    )


@bot.message_handler(commands=["project"])
def create_project(message):
    parts = message.text.split(maxsplit=1)

    if len(parts) < 2:
        bot.reply_to(
            message,
            "اكتب طلب المشروع بعد الأمر.\n"
            "مثال:\n/project أنشئ تطبيق آلة حاسبة بلغة HTML وCSS وJavaScript"
        )
        return

    request_text = parts[1]

    status = bot.reply_to(
        message,
        "⏳ SAKUN AI يعمل على إنشاء المشروع..."
    )

    try:
        answer = ask_ai(request_text, PROJECT_PROMPT)
        zip_file, project_name = make_zip(answer)

        bot.send_document(
            message.chat.id,
            (f"{project_name}.zip", zip_file),
            caption=(
                f"✅ تم تجهيز ملفات {project_name}\n"
                "افتح ZIP واستخرج الملفات ثم افتح مجلد المشروع في Acode."
            )
        )

        bot.delete_message(message.chat.id, status.message_id)

    except Exception:
        logging.exception("Project creation failed")
        bot.reply_to(
            message,
            "تعذر إنشاء المشروع.\n"
            "قد يكون رد الذكاء الاصطناعي غير صالح أو الخدمة مشغولة. حاول مجدداً."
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
        logging.exception("Chat failed")
        bot.reply_to(
            message,
            "تعذر الاتصال بالذكاء الاصطناعي. حاول لاحقاً."
        )


if __name__ == "__main__":
    logging.info("SAKUN AI is starting...")
    bot.infinity_polling(skip_pending=True)
