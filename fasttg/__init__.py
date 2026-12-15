"""
fasttg - Ultra simple Telegram Bot building toolkit.
Supports TeleBot (sync), Aiogram 3 (async), Pyrogram (MTProto), and MongoDB (fastmon).
"""

from .bot import FastBot
from .keyboards import ikb, inline, menu, rkb, btn, hide_menu
from .flow import Flow, Conversation

def __getattr__(name):
    if name == "FastAioBot":
        from .aio import FastAioBot
        return FastAioBot
    elif name == "FastPyroBot":
        from .pyro import FastPyroBot
        return FastPyroBot
    elif name in ("FastMon", "FastAsyncMon", "FastAioMon"):
        import fastmon
        return getattr(fastmon, name)
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

__all__ = [
    "FastBot",
    "FastAioBot",
    "FastPyroBot",
    "FastMon",
    "FastAsyncMon",
    "FastAioMon",
    "ikb",
    "inline",
    "menu",
    "rkb",
    "btn",
    "hide_menu",
    "Flow",
    "Conversation",
]
