# 🎓 Bolalar uchun ta'lim-o'yin Telegram boti

Bu bot bolalarga (va oilaga) mo'ljallangan bo'lib, o'ynab-o'ynab bilim
oladigan uchta o'yinni taklif qiladi:

- 🔢 **Matematika o'yini** — Oson / O'rta / Qiyin darajalarda hisoblash
- 🧩 **Topishmoqlar** — o'zbek xalq topishmoqlari
- 📖 **Ertak savollari** — mashhur ertaklar bo'yicha viktorina

Har bir to'g'ri javob uchun foydalanuvchi ball to'playdi (`/score` orqali
ko'rish mumkin).

---

## 1-qadam: Bot yaratish (BotFather orqali)

1. Telegram'da **@BotFather** ni toping va `/start` bosing.
2. `/newbot` buyrug'ini yuboring.
3. Botga nom bering (masalan: *Bolalar O'yin Boti*).
4. Foydalanuvchi nomi (username) bering — oxiri `bot` bilan tugashi kerak
   (masalan: `bolalar_oyin_bot`).
5. BotFather sizga bir **token** beradi — bu tokenni saqlab qo'ying, hech
   kimga bermang!

## 2-qadam: Kompyuteringizga o'rnatish

```bash
# Kerakli kutubxonani o'rnating
pip install -r requirements.txt

# Token'ni muhit o'zgaruvchisiga qo'ying
export BOT_TOKEN="sizning_tokeningiz_shu_yerda"
```

Windows uchun (PowerShell):
```powershell
$env:BOT_TOKEN="sizning_tokeningiz_shu_yerda"
```

## 3-qadam: Botni ishga tushirish

```bash
python bot.py
```

Konsolda `"Bot ishga tushdi..."` degan xabarni ko'rsangiz — bot ishlayapti!
Endi Telegram'da botingizni oching va `/start` bosing.

---

## 📁 Fayllar tuzilishi

```
kids_bot/
├── bot.py             # Asosiy bot kodi
├── requirements.txt   # Kerakli Python kutubxonalari
└── README.md          # Ushbu qo'llanma
```

---

## 🚀 Botni doim ishlab turishi uchun (server/hosting)

Kompyuteringizni o'chirsangiz, bot ham to'xtaydi. Botni 24/7 ishlashi
uchun quyidagi bepul xizmatlardan birini ishlatishingiz mumkin:

- **Railway.app** — GitHub repo orqali osongina joylashtirish mumkin
- **Render.com** — bepul "Background Worker" xizmati
- **VPS server** (masalan, arzon Uzbek yoki xorijiy provayderlar) —
  `screen` yoki `systemd` yordamida doimiy ishlatish

Bu xizmatlarga joylashtirish uchun yordam kerak bo'lsa, so'rang!

---

## 🛠 Botni kengaytirish g'oyalari

Kelajakda quyidagilarni qo'shishingiz mumkin:
- Yosh guruhiga qarab savollarni avtomatik moslashtirish
- Reyting jadvali (eng ko'p ball to'plaganlar)
- Ovozli topishmoqlar yoki rasmli savollar
- Kunlik "kun savoli" — har kuni bitta yangi savol
- Ota-onalar uchun bolaning progressini ko'rish paneli

---

Savol yoki muammo bo'lsa, kodni o'zgartirish yoki yangi funksiya qo'shish
bo'yicha yordam kerak bo'lsa — bemalol so'rang! 😊
