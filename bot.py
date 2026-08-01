# -*- coding: utf-8 -*-
"""
Bolalar uchun ta'lim-o'yin Telegram boti
==========================================
Bu bot bolalarga (va oila a'zolariga) mo'ljallangan bo'lib, quyidagi
o'yinlarni taklif qiladi:

  1. 🔢 Matematika o'yini  — 3 ta qiyinlik darajasi (Oson / O'rta / Qiyin)
  2. 🧩 Topishmoqlar        — o'zbek xalq topishmoqlari
  3. 📖 Ertak savollari     — mashhur ertaklar bo'yicha viktorina

Bonus dunyosi:
  - 🔥 Kunlik streak
  - 🏅 Yutuqlar/nishonlar
  - 🐾 Hayvon to'plash o'yini
  - 🏆 Haftalik va umumiy TOP reyting
  - 🪙 Coin tizimi va 🛒 do'kon
  - 🎁 Kunlik bonus
  - 🎯 Kunlik missiya
  - 🎡 Omad g'ildiragi
  - 👥 Referal tizimi (do'st taklif qilish)
  - 📈 Level / XP tizimi
  - 💬 Fikr-mulohaza bo'limi

Ishga tushirish:
    1. requirements.txt dagi kutubxonalarni o'rnating:
         pip install -r requirements.txt
    2. BOT_TOKEN muhit o'zgaruvchisini @BotFather dan olingan token bilan
       to'ldiring.
    3. (ixtiyoriy) ADMIN_ID muhit o'zgaruvchisiga o'z Telegram ID'ingizni
       qo'ysangiz, fikr-mulohazalar sizga forward qilinadi.
    4. python bot.py

Muallif: Claude yordamida yaratildi.
"""

import asyncio
import logging
import os
import random
from datetime import date, timedelta

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart, Command, CommandObject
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
BOT_USERNAME = os.getenv("BOT_USERNAME", "bolalar_oyin_uz_bot")
ADMIN_ID = os.getenv("ADMIN_ID")  # ixtiyoriy: fikr-mulohazalar shu ID'ga yuboriladi

# --------------------------------------------------------------------------
# MA'LUMOTLAR BAZASI (xotirada, oddiy dict orqali)
# --------------------------------------------------------------------------

USER_SCORES: dict[int, int] = {}           # to'g'ri javoblar soni (= XP)
USER_NAMES: dict[int, str] = {}            # {user_id: ism}
USER_STREAK: dict[int, dict] = {}          # {"streak": int, "last_date": iso}
USER_ANIMALS: dict[int, set] = {}          # to'plangan hayvonlar
USER_ACHIEVEMENTS: dict[int, set] = {}     # ochilgan yutuq chegaralari
CURRENT_QUESTION: dict[int, dict] = {}     # joriy savol ma'lumoti

USER_COINS: dict[int, int] = {}            # coin balansi
USER_LAST_BONUS: dict[int, str] = {}       # kunlik bonus olingan sana
USER_LAST_WHEEL: dict[int, str] = {}       # omad g'ildiragi aylantirilgan sana
USER_MISSION: dict[int, dict] = {}         # {"date": iso, "count": int, "claimed": bool}
USER_VIP: dict[int, bool] = {}             # do'kondan sotib olingan unvon
USER_REFERRALS: dict[int, set] = {}        # kim kimni taklif qilgani
USER_REFERRED = set()                      # allaqachon referal orqali kirganlar
USER_WEEKLY_SCORE: dict[int, dict] = {}    # {"week": "2026-W31", "score": int}
USER_AWAITING_FEEDBACK: set = set()        # fikr yozishni kutayotgan foydalanuvchilar

# --------------------------------------------------------------------------
# HAYVONLAR TO'PLAMI
# --------------------------------------------------------------------------

ANIMALS = [
    "🐶 Kuchukcha", "🐱 Mushukcha", "🐰 Quyoncha", "🦊 Tulkicha",
    "🐻 Ayiqcha", "🐼 Pandacha", "🦁 Sherbola", "🐯 Yo'lbarscha",
    "🐨 Koalacha", "🐷 Cho'chqacha", "🐸 Qurbaqacha", "🐵 Maymuncha",
    "🐔 Jo'jacha", "🦉 Boyqushcha", "🦋 Kapalakcha", "🐢 Toshbaqacha",
    "🐬 Delfincha", "🦒 Jirafacha", "🐘 Filcha", "🦄 Yakkashoxcha",
]

ANIMAL_CHANCE = 0.4          # to'g'ri javobdan keyin hayvon topilish ehtimoli
COINS_PER_CORRECT = 1        # har to'g'ri javob uchun coin
SHOP_ANIMAL_PRICE = 30       # do'kondan hayvon sotib olish narxi
SHOP_VIP_PRICE = 100         # VIP unvon narxi
DAILY_BONUS_RANGE = (5, 15)
MISSION_TARGET = 5           # kunlik missiya: N ta to'g'ri javob
MISSION_REWARD = 10
REFERRAL_REWARD = 20
WHEEL_REWARDS = [5, 10, 10, 15, 15, 20, 50]  # 50 kamdan-kam tushadi

# --------------------------------------------------------------------------
# YUTUQLAR (ball chegaralariga qarab, coin bonusi bilan)
# --------------------------------------------------------------------------

ACHIEVEMENTS = [
    (5, "🥉 Boshlovchi", "5 ta to'g'ri javob berdingiz!", 10),
    (10, "🥈 Bilimdon", "10 ta to'g'ri javob berdingiz!", 15),
    (25, "🥇 Ustoz", "25 ta to'g'ri javob berdingiz!", 25),
    (50, "💎 Chempion", "50 ta to'g'ri javob berdingiz!", 50),
    (100, "👑 Afsonaviy", "100 ta to'g'ri javob berdingiz! Siz haqiqiy afsonasiz!", 100),
]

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
    ("«Zumrad va Qimmat» ertagida Zumrad qanday xarakterga ega edi?",
     ["Mehribon va mehnatsevar", "Yolg'onchi va yalqov", "Qo'rqoq", "Bilimdon"], 0),
    ("«Uch tulki» ertagida hayvonlar necha marta hiyla ishlatishadi?",
     ["1", "2", "3", "4"], 2),
    ("«Bo'ri va Yetti uloq» ertagida uloqlar onasini qanday tanishgan?",
     ["Ovozidan", "Rangidan", "Hidi dan", "Bo'yidan"], 0),
    ("«Oltin baliqcha» ertagi qaysi xalqning mashhur ertagi?",
     ["Rus", "Fransuz", "Xitoy", "Ingliz"], 0),
    ("«Uch og'a-ini botirlar» ertagida botirlar nechta edi?",
     ["2", "3", "4", "5"], 1),
    ("«Alpomish» dostonida bosh qahramon qanday sifatga ega edi?",
     ["Botir va jasur", "Qo'rqoq", "Yolg'onchi", "Yalqov"], 0),
    ("«Tulki va Turna» ertagida turna tulkini qanday idishda mehmon qildi?",
     ["Uzun bo'yinli ko'za", "Tekis likopcha", "Chuqur kosa", "Piyola"], 0),
    ("«Uch quyon» ertagida quyonlar kimdan qo'rqishadi?",
     ["Bo'ridan", "Tulkidan", "Ayiqdan", "Yo'lbarsdan"], 1),
    ("«Rustamxon» ertagida bosh qahramon nima uchun mashhur?",
     ["Kuchi va mardligi bilan", "Boyligi bilan", "Go'zalligi bilan", "Bilimi bilan"], 0),
    ("«Malika ayozgul» ertagi qaysi fasl haqida ko'proq hikoya qiladi?",
     ["Qish", "Yoz", "Bahor", "Kuz"], 0),
    ("«Uch og'ayni polvon» ertagida polvonlar nima bilan kurashadi?",
     ["Devlar bilan", "Ayiqlar bilan", "Bo'rilar bilan", "Bir-birlari bilan"], 0),
    ("«Yalqov bola» ertagi bolalarga qanday saboq beradi?",
     ["Mehnat qilish kerakligini", "Yolg'on gapirmaslikni", "Katta hurmat qilishni", "Tejamkor bo'lishni"], 0),
    ("«Zumrad va Qimmat» ertagida Qimmat qanday xarakterga ega edi?",
     ["Yomon va yolg'onchi", "Mehribon", "Bilimdon", "Botir"], 0),
    ("«Sehrli qalpoqcha» ertagida qalpoqcha egasiga nima qilishga yordam beradi?",
     ["Ko'zga ko'rinmaslik", "Uchish", "Tez yugurish", "Kuchli bo'lish"], 0),
    ("Ertaklarda odatda voqealar qanday so'z bilan boshlanadi?",
     ["Bir bor ekan, bir yo'q ekan", "Kunlardan bir kuni", "Uzoq-uzoq yillar avval", "Bir mamlakatda"], 0),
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
            [KeyboardButton(text="🎮 Bonus dunyosi")],
            [KeyboardButton(text="🏅 Profilim")],
        ],
        resize_keyboard=True,
    )


def bonus_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎁 Kunlik bonus"), KeyboardButton(text="🎡 Omad g'ildiragi")],
            [KeyboardButton(text="🎯 Kunlik missiya"), KeyboardButton(text="🛒 Do'kon")],
            [KeyboardButton(text="👥 Do'st taklif qilish"), KeyboardButton(text="🐾 Hayvonlarim")],
            [KeyboardButton(text="🏆 Umumiy TOP"), KeyboardButton(text="📅 Haftalik TOP")],
            [KeyboardButton(text="💬 Fikr bildirish")],
            [KeyboardButton(text="⬅️ Asosiy menyu")],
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


def shop_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text=f"🐾 Tasodifiy hayvon — {SHOP_ANIMAL_PRICE} coin",
                callback_data="shop_animal",
            )],
            [InlineKeyboardButton(
                text=f"⭐ VIP unvon — {SHOP_VIP_PRICE} coin",
                callback_data="shop_vip",
            )],
        ]
    )


# --------------------------------------------------------------------------
# YORDAMCHI FUNKSIYALAR
# --------------------------------------------------------------------------


def generate_math_problem(level: str):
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


def current_week_key() -> str:
    y, w, _ = date.today().isocalendar()
    return f"{y}-W{w}"


def get_level(xp: int) -> tuple[int, int, int]:
    """XP asosida level hisoblaydi. Qaytaradi: (level, joriy_level_ichidagi_xp, kerakli_xp)."""
    per_level = 10
    level = xp // per_level + 1
    xp_in_level = xp % per_level
    return level, xp_in_level, per_level


def update_streak(user_id: int) -> tuple[int, bool]:
    today = date.today()
    info = USER_STREAK.get(user_id)

    if not info:
        USER_STREAK[user_id] = {"streak": 1, "last_date": today.isoformat()}
        return 1, True

    last_date = date.fromisoformat(info["last_date"])
    if last_date == today:
        return info["streak"], False
    elif last_date == today - timedelta(days=1):
        info["streak"] += 1
        info["last_date"] = today.isoformat()
        return info["streak"], True
    else:
        info["streak"] = 1
        info["last_date"] = today.isoformat()
        return 1, True


def update_weekly_score(user_id: int, points: int = 1) -> None:
    week = current_week_key()
    info = USER_WEEKLY_SCORE.get(user_id)
    if not info or info["week"] != week:
        USER_WEEKLY_SCORE[user_id] = {"week": week, "score": points}
    else:
        info["score"] += points


def update_daily_mission(user_id: int) -> int:
    """Kunlik missiya hisoblagichini oshiradi. Qaytaradi: joriy hisoblagich."""
    today = date.today().isoformat()
    info = USER_MISSION.get(user_id)
    if not info or info["date"] != today:
        info = {"date": today, "count": 0, "claimed": False}
        USER_MISSION[user_id] = info
    info["count"] += 1
    return info["count"]


async def award_point(message: Message, user_id: int) -> None:
    """Ball(XP) va coin qo'shadi, hayvon/yutuq/missiya tekshiradi."""
    USER_SCORES[user_id] = USER_SCORES.get(user_id, 0) + 1
    USER_COINS[user_id] = USER_COINS.get(user_id, 0) + COINS_PER_CORRECT
    update_weekly_score(user_id)
    score = USER_SCORES[user_id]

    # Yutuq tekshirish
    unlocked = USER_ACHIEVEMENTS.setdefault(user_id, set())
    for threshold, title, desc, bonus_coins in ACHIEVEMENTS:
        if score == threshold and threshold not in unlocked:
            unlocked.add(threshold)
            USER_COINS[user_id] += bonus_coins
            await message.answer(
                f"🎉 <b>Yangi yutuq ochildi!</b>\n{title}\n<i>{desc}</i>\n"
                f"🪙 Bonus: <b>+{bonus_coins} coin</b>!",
                parse_mode="HTML",
            )

    # Hayvon tekshirish (tasodifiy)
    if random.random() < ANIMAL_CHANCE:
        collected = USER_ANIMALS.setdefault(user_id, set())
        available = [a for a in ANIMALS if a not in collected]
        if available:
            new_animal = random.choice(available)
            collected.add(new_animal)
            await message.answer(
                f"🎁 <b>Siz yangi hayvon topdingiz:</b> {new_animal}\n"
                f"To'plamingizda hozir: {len(collected)}/{len(ANIMALS)} ta hayvon!",
                parse_mode="HTML",
            )

    # Kunlik missiya tekshirish
    count = update_daily_mission(user_id)
    mission_info = USER_MISSION[user_id]
    if count == MISSION_TARGET and not mission_info["claimed"]:
        mission_info["claimed"] = True
        USER_COINS[user_id] += MISSION_REWARD
        await message.answer(
            f"🎯 <b>Kunlik missiya bajarildi!</b>\n"
            f"Bugun {MISSION_TARGET} ta to'g'ri javob berdingiz.\n"
            f"🪙 Mukofot: <b>+{MISSION_REWARD} coin</b>!",
            parse_mode="HTML",
        )


# --------------------------------------------------------------------------
# ROUTER VA HANDLERLAR
# --------------------------------------------------------------------------

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject):
    user_id = message.from_user.id
    is_new_user = user_id not in USER_SCORES

    USER_SCORES.setdefault(user_id, 0)
    USER_COINS.setdefault(user_id, 0)
    USER_NAMES[user_id] = message.from_user.first_name or "Foydalanuvchi"

    # Referal tekshirish (faqat butunlay yangi foydalanuvchi uchun)
    if is_new_user and command.args and user_id not in USER_REFERRED:
        try:
            referrer_id = int(command.args)
            if referrer_id != user_id and referrer_id in USER_NAMES:
                USER_COINS[referrer_id] = USER_COINS.get(referrer_id, 0) + REFERRAL_REWARD
                USER_REFERRALS.setdefault(referrer_id, set()).add(user_id)
                USER_REFERRED.add(user_id)
                try:
                    await message.bot.send_message(
                        referrer_id,
                        f"👥 <b>{USER_NAMES[user_id]}</b> sizning taklifingiz orqali botga qo'shildi!\n"
                        f"🪙 Bonus: <b>+{REFERRAL_REWARD} coin</b>!",
                        parse_mode="HTML",
                    )
                except Exception:
                    pass
        except ValueError:
            pass

    streak, is_new_day = update_streak(user_id)

    streak_text = ""
    if is_new_day:
        if streak == 1:
            streak_text = "\n\n🔥 Bugungi kuningiz boshlandi! Har kuni kiring, streak'ingizni oshiring!"
        else:
            streak_text = f"\n\n🔥 Ketma-ket <b>{streak}-kun</b>! Ajoyib davomiylik!"

    await message.answer(
        f"Assalomu alaykum, {message.from_user.first_name}! 👋\n\n"
        "Men bolalar uchun ta'lim-o'yin botiman. Quyidagi o'yinlardan birini "
        "tanlang va bilimingizni sinab ko'ring:\n\n"
        "🔢 <b>Matematika o'yini</b> — hisoblash mashqlari\n"
        "🧩 <b>Topishmoqlar</b> — o'zbek xalq topishmoqlari\n"
        "📖 <b>Ertak savollari</b> — sevimli ertaklar bo'yicha savollar\n\n"
        "🎮 <b>Bonus dunyosi</b> tugmasida coin, do'kon, omad g'ildiragi va "
        "boshqa qiziqarli narsalar bor!"
        f"{streak_text}",
        reply_markup=main_menu_kb(),
        parse_mode="HTML",
    )


@router.message(F.text == "🎮 Bonus dunyosi")
async def bonus_world(message: Message):
    await message.answer(
        "🎮 <b>Bonus dunyosiga xush kelibsiz!</b>\n\n"
        "Bu yerda coin to'plashingiz, do'kondan narsa sotib olishingiz, "
        "do'stlaringizni taklif qilishingiz va boshqa qiziqarli narsalarni "
        "qilishingiz mumkin.",
        reply_markup=bonus_menu_kb(),
        parse_mode="HTML",
    )


@router.message(F.text == "⬅️ Asosiy menyu")
async def back_to_main(message: Message):
    await message.answer("Asosiy menyu:", reply_markup=main_menu_kb())


@router.message(Command("score"))
@router.message(F.text == "🏅 Profilim")
async def show_score(message: Message):
    user_id = message.from_user.id
    score = USER_SCORES.get(user_id, 0)
    coins = USER_COINS.get(user_id, 0)
    streak_info = USER_STREAK.get(user_id, {"streak": 0})
    animals_count = len(USER_ANIMALS.get(user_id, set()))
    unlocked = USER_ACHIEVEMENTS.get(user_id, set())
    level, xp_in_level, per_level = get_level(score)
    vip_text = " ⭐ VIP" if USER_VIP.get(user_id) else ""

    if unlocked:
        badge_titles = [title for t, title, _, _ in ACHIEVEMENTS if t in unlocked]
        badges_text = "\n".join(f"  {b}" for b in badge_titles)
    else:
        badges_text = "  Hali yutuq yo'q — o'ynashda davom eting!"

    await message.answer(
        f"📊 <b>Sizning profilingiz{vip_text}</b>\n\n"
        f"📈 Level: <b>{level}</b> ({xp_in_level}/{per_level} XP)\n"
        f"🏆 Jami to'g'ri javob: <b>{score}</b>\n"
        f"🪙 Coin: <b>{coins}</b>\n"
        f"🔥 Streak: <b>{streak_info['streak']} kun</b>\n"
        f"🐾 Hayvonlar: <b>{animals_count}/{len(ANIMALS)}</b>\n\n"
        f"🏅 <b>Yutuqlar:</b>\n{badges_text}",
        parse_mode="HTML",
    )


@router.message(F.text == "🐾 Hayvonlarim")
async def show_animals(message: Message):
    user_id = message.from_user.id
    collected = USER_ANIMALS.get(user_id, set())

    if not collected:
        await message.answer(
            "🐾 Hali hayvon topmadingiz. To'g'ri javob berganingizda "
            "tasodifiy hayvon topilishi mumkin, yoki do'kondan sotib olishingiz mumkin!"
        )
        return

    animals_list = "\n".join(sorted(collected))
    await message.answer(
        f"🐾 <b>Sizning hayvonlar to'plamingiz</b> ({len(collected)}/{len(ANIMALS)}):\n\n"
        f"{animals_list}",
        parse_mode="HTML",
    )


@router.message(Command("top"))
@router.message(F.text == "🏆 Umumiy TOP")
async def show_leaderboard(message: Message):
    if not USER_SCORES:
        await message.answer("Hali hech kim o'ynamagan. Birinchi bo'ling!")
        return

    top_users = sorted(USER_SCORES.items(), key=lambda x: x[1], reverse=True)[:100]
    medals = ["🥇", "🥈", "🥉"]

    lines = ["🏆 <b>Umumiy TOP reyting</b>\n"]
    for i, (uid, score) in enumerate(top_users[:15]):
        name = USER_NAMES.get(uid, "Foydalanuvchi")
        vip = " ⭐" if USER_VIP.get(uid) else ""
        prefix = medals[i] if i < 3 else f"{i + 1}."
        lines.append(f"{prefix} {name}{vip} — <b>{score}</b> ball")

    user_id = message.from_user.id
    ranked = sorted(USER_SCORES.items(), key=lambda x: x[1], reverse=True)
    user_rank = next((i + 1 for i, (uid, _) in enumerate(ranked) if uid == user_id), None)
    if user_rank and user_rank > 15:
        lines.append(f"\n...\nSizning o'rningiz: <b>{user_rank}</b>-o'rin")

    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(F.text == "📅 Haftalik TOP")
async def show_weekly_leaderboard(message: Message):
    week = current_week_key()
    weekly = {
        uid: info["score"]
        for uid, info in USER_WEEKLY_SCORE.items()
        if info["week"] == week
    }

    if not weekly:
        await message.answer("Bu hafta hali hech kim o'ynamagan. Birinchi bo'ling!")
        return

    top_users = sorted(weekly.items(), key=lambda x: x[1], reverse=True)[:100]
    medals = ["🥇", "🥈", "🥉"]

    lines = [f"📅 <b>Haftalik TOP reyting</b> ({week})\n"]
    for i, (uid, score) in enumerate(top_users[:15]):
        name = USER_NAMES.get(uid, "Foydalanuvchi")
        prefix = medals[i] if i < 3 else f"{i + 1}."
        lines.append(f"{prefix} {name} — <b>{score}</b> ball")

    await message.answer("\n".join(lines), parse_mode="HTML")


@router.message(F.text == "🎁 Kunlik bonus")
async def daily_bonus(message: Message):
    user_id = message.from_user.id
    today = date.today().isoformat()

    if USER_LAST_BONUS.get(user_id) == today:
        await message.answer("🎁 Siz bugungi bonusni allaqachon oldingiz. Ertaga qayting!")
        return

    reward = random.randint(*DAILY_BONUS_RANGE)
    USER_LAST_BONUS[user_id] = today
    USER_COINS[user_id] = USER_COINS.get(user_id, 0) + reward

    await message.answer(
        f"🎁 <b>Kunlik bonusingiz:</b> +{reward} coin! 🪙\n"
        f"Joriy balans: <b>{USER_COINS[user_id]}</b> coin",
        parse_mode="HTML",
    )


@router.message(F.text == "🎡 Omad g'ildiragi")
async def lucky_wheel(message: Message):
    user_id = message.from_user.id
    today = date.today().isoformat()

    if USER_LAST_WHEEL.get(user_id) == today:
        await message.answer("🎡 Siz bugun allaqachon aylantirdingiz. Ertaga qayting!")
        return

    USER_LAST_WHEEL[user_id] = today
    reward = random.choice(WHEEL_REWARDS)
    USER_COINS[user_id] = USER_COINS.get(user_id, 0) + reward

    extra = " 🎉 KATTA YUTUQ!" if reward >= 50 else ""
    await message.answer(
        f"🎡 G'ildirak aylandi... 🌀\n\n"
        f"Siz yutdingiz: <b>+{reward} coin</b>! 🪙{extra}\n"
        f"Joriy balans: <b>{USER_COINS[user_id]}</b> coin",
        parse_mode="HTML",
    )


@router.message(F.text == "🎯 Kunlik missiya")
async def show_mission(message: Message):
    user_id = message.from_user.id
    today = date.today().isoformat()
    info = USER_MISSION.get(user_id)

    if not info or info["date"] != today:
        count = 0
        claimed = False
    else:
        count = info["count"]
        claimed = info["claimed"]

    status = "✅ Bajarildi!" if claimed else f"{min(count, MISSION_TARGET)}/{MISSION_TARGET}"
    await message.answer(
        f"🎯 <b>Bugungi missiya</b>\n\n"
        f"{MISSION_TARGET} ta savolga to'g'ri javob bering.\n"
        f"Holat: <b>{status}</b>\n"
        f"Mukofot: 🪙 {MISSION_REWARD} coin",
        parse_mode="HTML",
    )


@router.message(F.text == "🛒 Do'kon")
async def show_shop(message: Message):
    user_id = message.from_user.id
    coins = USER_COINS.get(user_id, 0)
    await message.answer(
        f"🛒 <b>Do'kon</b>\n\nSizning balansingiz: 🪙 <b>{coins}</b> coin\n\n"
        "Nima sotib olmoqchisiz?",
        reply_markup=shop_kb(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "shop_animal")
async def buy_animal(callback: CallbackQuery):
    user_id = callback.from_user.id
    coins = USER_COINS.get(user_id, 0)

    if coins < SHOP_ANIMAL_PRICE:
        await callback.answer("Coin yetarli emas! 🪙", show_alert=True)
        return

    collected = USER_ANIMALS.setdefault(user_id, set())
    available = [a for a in ANIMALS if a not in collected]

    if not available:
        await callback.answer("Siz allaqachon barcha hayvonlarni yig'gansiz! 🎉", show_alert=True)
        return

    USER_COINS[user_id] -= SHOP_ANIMAL_PRICE
    new_animal = random.choice(available)
    collected.add(new_animal)

    await callback.message.answer(
        f"🎉 Siz sotib oldingiz: <b>{new_animal}</b>\n"
        f"Qolgan balans: 🪙 <b>{USER_COINS[user_id]}</b>",
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data == "shop_vip")
async def buy_vip(callback: CallbackQuery):
    user_id = callback.from_user.id
    coins = USER_COINS.get(user_id, 0)

    if USER_VIP.get(user_id):
        await callback.answer("Sizda allaqachon VIP unvon bor!", show_alert=True)
        return

    if coins < SHOP_VIP_PRICE:
        await callback.answer("Coin yetarli emas! 🪙", show_alert=True)
        return

    USER_COINS[user_id] -= SHOP_VIP_PRICE
    USER_VIP[user_id] = True

    await callback.message.answer(
        f"⭐ Tabriklaymiz! Endi sizda <b>VIP unvon</b> bor.\n"
        f"Bu unvon reyting jadvalida ismingiz yonida ko'rinadi!\n"
        f"Qolgan balans: 🪙 <b>{USER_COINS[user_id]}</b>",
        parse_mode="HTML",
    )
    await callback.answer()


@router.message(F.text == "👥 Do'st taklif qilish")
async def referral_link(message: Message):
    user_id = message.from_user.id
    link = f"https://t.me/{BOT_USERNAME}?start={user_id}"
    referred_count = len(USER_REFERRALS.get(user_id, set()))

    await message.answer(
        f"👥 <b>Do'stlaringizni taklif qiling!</b>\n\n"
        f"Har bir yangi do'st uchun <b>{REFERRAL_REWARD} coin</b> olasiz.\n\n"
        f"Sizning shaxsiy havolangiz:\n{link}\n\n"
        f"Hozirgacha taklif qilganlaringiz: <b>{referred_count}</b> ta",
        parse_mode="HTML",
    )


@router.message(F.text == "💬 Fikr bildirish")
async def ask_feedback(message: Message):
    USER_AWAITING_FEEDBACK.add(message.from_user.id)
    await message.answer(
        "💬 Bot haqida fikringizni, taklif yoki muammoingizni yozing. "
        "Xabaringiz yuboriladi:"
    )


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

    chosen_text = None
    for row in callback.message.reply_markup.inline_keyboard:
        for btn in row:
            if btn.callback_data == callback.data:
                chosen_text = btn.text
    is_correct = chosen_text == q["answer"]

    if is_correct:
        await award_point(callback.message, user_id)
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
        await award_point(callback.message, user_id)
        await callback.message.answer("✅ To'g'ri javob! Zo'r bilasiz ertaklarni!")
    else:
        await callback.message.answer(f"❌ Noto'g'ri. To'g'ri javob: {q['answer']}")

    await callback.answer()
    await send_tale_question(callback.message, user_id)


@router.message()
async def free_text_handler(message: Message):
    user_id = message.from_user.id

    # Fikr-mulohaza kutilayotgan bo'lsa
    if user_id in USER_AWAITING_FEEDBACK:
        USER_AWAITING_FEEDBACK.discard(user_id)
        name = USER_NAMES.get(user_id, "Foydalanuvchi")
        if ADMIN_ID:
            try:
                await message.bot.send_message(
                    ADMIN_ID,
                    f"💬 Yangi fikr-mulohaza\n{name} (ID: {user_id}):\n\n{message.text}",
                )
            except Exception:
                logger.warning("Fikr-mulohazani adminga yuborib bo'lmadi.")
        await message.answer("Rahmat! Fikringiz qabul qilindi. 💙")
        return

    q = CURRENT_QUESTION.get(user_id)

    if q and q["type"] == "riddle":
        if normalize(message.text) == normalize(q["answer"]):
            await award_point(message, user_id)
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
