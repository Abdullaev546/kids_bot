# -*- coding: utf-8 -*-
"""
Bolalar uchun ta'lim-o'yin Telegram boti
==========================================
Bu bot bolalarga (va oila a'zolariga) mo'ljallangan bo'lib, quyidagi
o'yinlarni taklif qiladi:

  1. 🔢 Matematika o'yini  — 3 ta qiyinlik darajasi (Oson / O'rta / Qiyin)
  2. 🧩 Topishmoqlar        — o'zbek xalq topishmoqlari
  3. 📖 Ertak savollari     — mashhur ertaklar bo'yicha viktorina

Har bir foydalanuvchi uchun ball (score) hisoblanadi va /score buyrug'i
orqali ko'rish mumkin.

Ishga tushirish:
    1. requirements.txt dagi kutubxonalarni o'rnating:
         pip install -r requirements.txt
    2. BOT_TOKEN muhit o'zgaruvchisini @BotFather dan olingan token bilan
       to'ldiring (pastga qarang yoki .env fayl yarating).
    3. python bot.py

Muallif: Claude yordamida yaratildi.
"""

import asyncio
import logging
import os
import random

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# SOZLAMALAR
# --------------------------------------------------------------------------

BOT_TOKEN = os.getenv("BOT_TOKEN", "SIZNING_BOT_TOKENINGIZ_BU_YERGA")

# --------------------------------------------------------------------------
# MA'LUMOTLAR BAZASI (xotirada, oddiy dict orqali)
# --------------------------------------------------------------------------

# Har bir foydalanuvchining ballari: {user_id: score}
USER_SCORES: dict[int, int] = {}

# Har bir foydalanuvchining joriy savoli haqida ma'lumot (to'g'ri javobni
# tekshirish uchun): {user_id: {"answer": ..., "type": "math"/"riddle"/"tale"}}
CURRENT_QUESTION: dict[int, dict] = {}

# --------------------------------------------------------------------------
# TOPISHMOQLAR VA ERTAK SAVOLLARI
# --------------------------------------------------------------------------

RIDDLES = [
    ("Osmonda uchar, qanoti yo'q, kunduzi ko'rinar, kechqurun yo'q.", "quyosh"),
    ("Kechasi chiqar, kunduzi yashirinar, yorug' yuzli.", "oy"),
    ("Yozda kiyim kiyar, qishda yechinar. Bu nima?", "daraxt"),
    ("Oq qopqoq, ichi shakar. Bu nima?", "qor"),
    ("Boshi bor, sochi yo'q, ko'zi bor, qoshi yo'q. Bu nima?", "igna"),
    ("Uzun-uzun, egiluvchan, yerni chopadi. Bu nima?", "ilon"),
    ("Ming ko'zli, lekin ko'rmaydi. Bu nima?", "elak"),
    ("Kichkina uy, derazasi yo'q, ichida jon bor. Bu nima?", "tuxum"),
    ("Yozda soya beradi, kuzda barglarini to'kadi. Bu nima?", "daraxt"),
    ("Suvda yuradi, baliq emas, patisi bor, qush emas. Bu nima?", "o'rdak"),
    ("Ertalab to'rt oyoq, kunduzi ikki oyoq, kechqurun uch oyoq. Bu kim?", "inson"),
    ("Rangi yashil, sochi qizil, tomog'i shirin. Bu nima?", "tarvuz"),
    ("Qishda uyqu, yozda o'yin, asalni yaxshi ko'radi. Bu kim?", "ayiq"),
    ("Uzun bo'yni, sariq-qora terisi, yaproqlarni yeydi. Bu kim?", "jirafa"),
    ("Kichkina, chaqqon, mo''ynali, don yig'adi qishga. Bu kim?", "sichqon"),
    ("Ikki quloq, uzun oyoq, sabzi yaxshi ko'radi. Bu kim?", "quyon"),
    ("Sakkiz oyoqli, to'r to'qiydi. Bu kim?", "o'rgimchak"),
    ("Kunduzi uxlaydi, kechasi ovga chiqadi, ko'zi katta. Bu kim?", "boyqush"),
    ("Bahorda ochiladi, hidi xush, tikanagi bor. Bu nima?", "atirgul"),
    ("Osmonda ranglar kamalak bo'lib chiqadi, yomg'irdan keyin. Bu nima?", "kamalak"),
    ("Sovuqda suvni qattiq qiladi, qo'lda ushlasang eriydi. Bu nima?", "muz"),
    ("Katta, kulrang, xartumi uzun, suv sepib yuvinadi. Bu kim?", "fil"),
    ("Yozda ko'kalamzor, qishda oq libos kiyadi. Bu nima?", "tog'"),
    ("Ertalab quyosh bilan uyg'onadi, qichqirib hammani turg'izadi. Bu kim?", "xo'roz"),
    ("To'rt g'ildirak, yo'lda yuradi, benzin ichadi. Bu nima?", "mashina"),
    ("Kitob to'la, ta'lim beradi, bolalar sevib boradi. Bu qayer?", "maktab"),
    ("Yozning issiq kunida sizni sovutadi, muzdan yasalgan. Bu nima?", "muzqaymoq"),
    ("Ikki ko'zi, bitta og'zi, lekin gapirmaydi, rasm chizadi. Bu nima?", "qo'g'irchoq"),
    ("Qanotlari bor, gullardan asal yig'adi, chaqib olishi mumkin. Bu kim?", "ari"),
    ("Baland osmonda uchadi, odamlarni tashiydi, qanoti bor. Bu nima?", "samolyot"),
]

TALE_QUESTIONS = [
    (
        "«Zumrad va Qimmat» ertagida Zumrad qanday xarakterga ega edi?",
        ["Mehribon va mehnatsevar", "Yolg'onchi va yalqov", "Qo'rqoq", "Bilimdon"],
        0,
    ),
    (
        "«Uch tulki» ertagida hayvonlar necha marta hiyla ishlatishadi?",
        ["1", "2", "3", "4"],
        2,
    ),
    (
        "«Bo'ri va Yetti uloq» ertagida uloqlar onasini qanday tanishgan?",
        ["Ovozidan", "Rangidan", "Hidi dan", "Bo'yidan"],
        0,
    ),
    (
        "«Oltin baliqcha» ertagi qaysi xalqning mashhur ertagi?",
        ["Rus", "Fransuz", "Xitoy", "Ingliz"],
        0,
    ),
    (
        "«Uch og'a-ini botirlar» ertagida botirlar nechta edi?",
        ["2", "3", "4", "5"],
        1,
    ),
    (
        "«Alpomish» dostonida bosh qahramon qanday sifatga ega edi?",
        ["Botir va jasur", "Qo'rqoq", "Yolg'onchi", "Yalqov"],
        0,
    ),
    (
        "«Tulki va Turna» ertagida turna tulkini qanday idishda mehmon qildi?",
        ["Uzun bo'yinli ko'za", "Tekis likopcha", "Chuqur kosa", "Piyola"],
        0,
    ),
    (
        "«Uch quyon» ertagida quyonlar kimdan qo'rqishadi?",
        ["Bo'ridan", "Tulkidan", "Ayiqdan", "Yo'lbarsdan"],
        1,
    ),
    (
        "«Rustamxon» ertagida bosh qahramon nima uchun mashhur?",
        ["Kuchi va mardligi bilan", "Boyligi bilan", "Go'zalligi bilan", "Bilimi bilan"],
        0,
    ),
    (
        "«Malika ayozgul» ertagi qaysi fasl haqida ko'proq hikoya qiladi?",
        ["Qish", "Yoz", "Bahor", "Kuz"],
        0,
    ),
    (
        "«Uch og'ayni polvon» ertagida polvonlar nima bilan kurashadi?",
        ["Devlar bilan", "Ayiqlar bilan", "Bo'rilar bilan", "Bir-birlari bilan"],
        0,
    ),
    (
        "«Yalqov bola» ertagi bolalarga qanday saboq beradi?",
        ["Mehnat qilish kerakligini", "Yolg'on gapirmaslikni", "Katta hurmat qilishni", "Tejamkor bo'lishni"],
        0,
    ),
    (
        "«Zumrad va Qimmat» ertagida Qimmat qanday xarakterga ega edi?",
        ["Yomon va yolg'onchi", "Mehribon", "Bilimdon", "Botir"],
        0,
    ),
    (
        "«Sehrli qalpoqcha» ertagida qalpoqcha egasiga nima qilishga yordam beradi?",
        ["Ko'zga ko'rinmaslik", "Uchish", "Tez yugurish", "Kuchli bo'lish"],
        0,
    ),
    (
        "Ertaklarda odatda voqealar qanday so'z bilan boshlanadi?",
        ["Bir bor ekan, bir yo'q ekan", "Kunlardan bir kuni", "Uzoq-uzoq yillar avval", "Bir mamlakatda"],
        0,
    ),
]

# --------------------------------------------------------------------------
# KLAVIATURALAR
# --------------------------------------------------------------------------


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔢 Matematika o'yini")],
            [KeyboardButton(text="🧩 Topishmoqlar")],
            [KeyboardButton(text="📖 Ertak savollari")],
            [KeyboardButton(text="🏆 Mening ballarim")],
        ],
        resize_keyboard=True,
    )


def math_level_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="😊 Oson", callback_data="math_level_easy"),
                InlineKeyboardButton(text="🙂 O'rta", callback_data="math_level_medium"),
                InlineKeyboardButton(text="😎 Qiyin", callback_data="math_level_hard"),
            ]
        ]
    )


def answer_options_kb(options: list[str], prefix: str) -> InlineKeyboardMarkup:
    """4 ta variant tugmasini 2x2 qilib chiqaradi."""
    buttons = [
        InlineKeyboardButton(text=opt, callback_data=f"{prefix}_{i}")
        for i, opt in enumerate(options)
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    return InlineKeyboardMarkup(inline_keyboard=rows)


# --------------------------------------------------------------------------
# YORDAMCHI FUNKSIYALAR
# --------------------------------------------------------------------------


def generate_math_problem(level: str):
    """Qiyinlik darajasiga qarab matematik masala yaratadi.
    Qaytaradi: (savol matni, to'g'ri javob, variantlar ro'yxati)
    """
    if level == "easy":
        a, b = random.randint(1, 10), random.randint(1, 10)
        op = random.choice(["+", "-"])
        if op == "-" and a < b:
            a, b = b, a
    elif level == "medium":
        a, b = random.randint(5, 30), random.randint(5, 30)
        op = random.choice(["+", "-", "*"])
        if op == "-" and a < b:
            a, b = b, a
        if op == "*":
            a, b = random.randint(2, 10), random.randint(2, 10)
    else:  # hard
        a, b = random.randint(10, 50), random.randint(10, 50)
        op = random.choice(["+", "-", "*"])
        if op == "-" and a < b:
            a, b = b, a
        if op == "*":
            a, b = random.randint(3, 12), random.randint(3, 12)

    if op == "+":
        correct = a + b
    elif op == "-":
        correct = a - b
    else:
        correct = a * b

    question = f"{a} {op} {b} = ?"

    # Noto'g'ri variantlar yaratish
    wrong_options = set()
    while len(wrong_options) < 3:
        delta = random.choice([-5, -3, -2, -1, 1, 2, 3, 5])
        candidate = correct + delta
        if candidate != correct and candidate not in wrong_options and candidate >= 0:
            wrong_options.add(candidate)

    options = [str(correct)] + [str(x) for x in wrong_options]
    random.shuffle(options)
    return question, str(correct), options


def normalize(text: str) -> str:
    return text.strip().lower().replace("'", "'").replace("`", "'")


# --------------------------------------------------------------------------
# ROUTER VA HANDLERLAR
# --------------------------------------------------------------------------

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    USER_SCORES.setdefault(message.from_user.id, 0)
    await message.answer(
        f"Assalomu alaykum, {message.from_user.first_name}! 👋\n\n"
        "Men bolalar uchun ta'lim-o'yin botiman. Quyidagi o'yinlardan birini "
        "tanlang va bilimingizni sinab ko'ring:\n\n"
        "🔢 <b>Matematika o'yini</b> — hisoblash mashqlari\n"
        "🧩 <b>Topishmoqlar</b> — o'zbek xalq topishmoqlari\n"
        "📖 <b>Ertak savollari</b> — sevimli ertaklar bo'yicha savollar\n\n"
        "Har to'g'ri javob uchun ball olasiz! 🏆",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


@router.message(Command("score"))
@router.message(F.text == "🏆 Mening ballarim")
async def show_score(message: Message):
    score = USER_SCORES.get(message.from_user.id, 0)
    await message.answer(f"Sizning ballaringiz: <b>{score}</b> 🏆", parse_mode="HTML")


@router.message(F.text == "🔢 Matematika o'yini")
async def math_menu(message: Message):
    await message.answer(
        "Qiyinlik darajasini tanlang:", reply_markup=math_level_kb()
    )


@router.callback_query(F.data.startswith("math_level_"))
async def math_start(callback: CallbackQuery):
    level = callback.data.replace("math_level_", "")
    await send_math_question(callback.message, callback.from_user.id, level)
    await callback.answer()


async def send_math_question(message: Message, user_id: int, level: str):
    question, correct, options = generate_math_problem(level)
    CURRENT_QUESTION[user_id] = {
        "type": "math",
        "answer": correct,
        "level": level,
    }
    await message.answer(
        f"🔢 <b>{question}</b>",
        reply_markup=answer_options_kb(options, "mathans"),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("mathans_"))
async def math_answer(callback: CallbackQuery):
    user_id = callback.from_user.id
    q = CURRENT_QUESTION.get(user_id)
    if not q or q["type"] != "math":
        await callback.answer("Savol topilmadi, yangi savol so'rang.", show_alert=True)
        return

    # Tugma matnidagi javobni callback orqali emas, xabar tugmasidan olamiz
    chosen_text = None
    for row in callback.message.reply_markup.inline_keyboard:
        for btn in row:
            if btn.callback_data == callback.data:
                chosen_text = btn.text
    is_correct = chosen_text == q["answer"]

    if is_correct:
        USER_SCORES[user_id] = USER_SCORES.get(user_id, 0) + 1
        await callback.message.answer("✅ To'g'ri! Ajoyib ish, davom eting!")
    else:
        await callback.message.answer(f"❌ Noto'g'ri. To'g'ri javob: {q['answer']}")

    await callback.answer()
    await send_math_question(callback.message, user_id, q["level"])


@router.message(F.text == "🧩 Topishmoqlar")
async def riddle_start(message: Message):
    await send_riddle(message, message.from_user.id)


async def send_riddle(message: Message, user_id: int):
    riddle_text, answer = random.choice(RIDDLES)
    CURRENT_QUESTION[user_id] = {"type": "riddle", "answer": answer}
    await message.answer(
        f"🧩 <b>Topishmoq:</b>\n{riddle_text}\n\nJavobingizni yozing:",
        parse_mode="HTML",
    )


@router.message(F.text == "📖 Ertak savollari")
async def tale_start(message: Message):
    await send_tale_question(message, message.from_user.id)


async def send_tale_question(message: Message, user_id: int):
    question, options, correct_idx = random.choice(TALE_QUESTIONS)
    correct_answer = options[correct_idx]
    CURRENT_QUESTION[user_id] = {"type": "tale", "answer": correct_answer}
    await message.answer(
        f"📖 <b>{question}</b>",
        reply_markup=answer_options_kb(options, "taleans"),
        parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("taleans_"))
async def tale_answer(callback: CallbackQuery):
    user_id = callback.from_user.id
    q = CURRENT_QUESTION.get(user_id)
    if not q or q["type"] != "tale":
        await callback.answer("Savol topilmadi.", show_alert=True)
        return

    chosen_text = None
    for row in callback.message.reply_markup.inline_keyboard:
        for btn in row:
            if btn.callback_data == callback.data:
                chosen_text = btn.text
    is_correct = chosen_text == q["answer"]

    if is_correct:
        USER_SCORES[user_id] = USER_SCORES.get(user_id, 0) + 1
        await callback.message.answer("✅ To'g'ri javob! Zo'r bilasiz ertaklarni!")
    else:
        await callback.message.answer(f"❌ Noto'g'ri. To'g'ri javob: {q['answer']}")

    await callback.answer()
    await send_tale_question(callback.message, user_id)


@router.message()
async def free_text_handler(message: Message):
    """Topishmoqqa yozma javobni tekshirish uchun."""
    user_id = message.from_user.id
    q = CURRENT_QUESTION.get(user_id)

    if q and q["type"] == "riddle":
        if normalize(message.text) == normalize(q["answer"]):
            USER_SCORES[user_id] = USER_SCORES.get(user_id, 0) + 1
            await message.answer("✅ To'g'ri topdingiz! Zo'r! 🎉")
        else:
            await message.answer(
                f"❌ Yo'q, bunday emas. To'g'ri javob: <b>{q['answer']}</b>",
                parse_mode="HTML",
            )
        await send_riddle(message, user_id)
    else:
        await message.answer(
            "Menyudan bir bo'limni tanlang 👇", reply_markup=main_menu_kb()
        )


# --------------------------------------------------------------------------
# ASOSIY ISHGA TUSHIRISH FUNKSIYASI
# --------------------------------------------------------------------------


async def main():
    if BOT_TOKEN == "SIZNING_BOT_TOKENINGIZ_BU_YERGA":
        logger.warning(
            "BOT_TOKEN sozlanmagan! @BotFather dan token oling va "
            "BOT_TOKEN muhit o'zgaruvchisiga qo'ying."
        )

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    logger.info("Bot ishga tushdi...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
