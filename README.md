# 🚀 Fast Telegram Bot Framework Suite

A unified toolkit supporting all major Telegram Python libraries with 1-line keyboards, 3-tier user roles, content protection, and zero-boilerplate polling.

---

## 📦 Installed Frameworks

| Framework | Best For | Module Folder | Fast Class | Import |
|---|---|---|---|---|
| **TeleBot** | Rapid sync bots & beginners | `fasttg/` | `FastBot` | `from fasttg import FastBot, ikb, menu` |
| **Aiogram 3** | High-performance async bots | `fast_aiogram/` | `FastAioBot` | `from fast_aiogram import FastAioBot, ikb, menu` |
| **Pyrogram** | MTProto clients & userbots | `fast_pyrogram/` | `FastPyroBot` | `from fast_pyrogram import FastPyroBot, ikb, menu` |
| **Telethon** | MTProto userbots | Installed globally | Standard Client | `import telethon` |

---

## ⚡ Unified Feature Matrix

All 3 frameworks share the exact same simple names:

| Feature | Syntax |
|---|---|
| **Inline Keyboard** | `ikb([[("Text", "https://url_or_callback")]])` |
| **Reply Menu** | `menu([["Button 1", "Button 2"]])` |
| **Register Command** | `@bot.cmd("start", doc="Start bot")` |
| **Button Click** | `@bot.click("prefix:")` |
| **Text Filter** | `@bot.text("Exact String")` |
| **Admin Only** | `@bot.admin()` |
| **Authorized Only** | `@bot.auth()` |
| **Guest Only** | `@bot.guest()` |
| **Protected Content** | `bot.send_safe(chat_id, text/photo)` |
| **Copy Without Watermark** | `bot.copy_post(from_ch, to_ch, msg_id)` |
| **Alert Admins** | `bot.alert_admin("text", menu=...)` |
| **Forward to Admin** | `bot.to_admin(msg, note="...")` |
| **Self-Destruct Msg** | `bot.send_temp(chat_id, "text", sec=5)` |
| **Start Polling** | `bot.run()` (or `bot.infinity_polling()`) |

---

## 📁 Folder Structure

```
d:\mera\mymodules\
├── fasttg/                   # TeleBot-based sync framework (Globally installed)
│   ├── bot.py
│   ├── keyboards.py
│   ├── flow.py
│   ├── aio.py
│   └── pyro.py
├── fast_aiogram/             # Aiogram 3 async framework
│   ├── bot.py
│   ├── keyboards.py
│   ├── bot_demo.py
│   └── README.md
├── fast_pyrogram/            # Pyrogram MTProto framework
│   ├── bot.py
│   ├── keyboards.py
│   ├── bot_demo.py
│   └── README.md
├── example_bot.py            # TeleBot demo
├── nested_bot.py             # Nested menus demo
├── Telegram_Bot_Fast_Development_Guide.pdf
└── README.md
```
