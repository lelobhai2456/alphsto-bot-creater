from setuptools import setup, find_packages

setup(
    name="fasttg",
    version="1.1.0",
    description="Universal Rapid Telegram Bot Framework (TeleBot, Aiogram 3, Pyrogram)",
    author="Antigravity Pair Programmer",
    packages=find_packages(),
    install_requires=[
        "pyTelegramBotAPI>=4.21.0",
        "aiogram>=3.3.0",
        "pyrogram>=2.0.106",
        "tgcrypto>=1.2.5",
        "telethon>=1.30.0"
    ],
    python_requires=">=3.8",
)
