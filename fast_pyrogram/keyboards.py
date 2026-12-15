"""
fast_pyrogram.keyboards - Ultra-fast 1-line keyboards for Pyrogram.
"""
from typing import List, Any
from pyrogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    WebAppInfo
)


def btn(text: str, action: str = "") -> InlineKeyboardButton:
    """Creates a single Pyrogram InlineKeyboardButton with auto-link detection."""
    action = action or text
    if action.startswith(("http://", "https://", "t.me/")):
        return InlineKeyboardButton(text=text, url=action)
    elif action.startswith("webapp:"):
        return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=action[7:]))
    elif action.startswith("switch:"):
        return InlineKeyboardButton(text=text, switch_inline_query=action[7:])
    return InlineKeyboardButton(text=text, callback_data=action)


def ikb(rows: List[Any], cols: int = 2) -> InlineKeyboardMarkup:
    """
    Creates an InlineKeyboardMarkup in Pyrogram in one line.

    Example:
        ikb([
            [("👍 Like", "like"), ("👎 Dislike", "dislike")],
            [("Google 🌐", "https://google.com")]
        ])
    """
    if not rows:
        return InlineKeyboardMarkup([])

    def _parse(item):
        if isinstance(item, InlineKeyboardButton):
            return item
        if isinstance(item, (tuple, list)):
            t = str(item[0])
            a = str(item[1]) if len(item) > 1 else t
            return btn(t, a)
        return btn(str(item), str(item))

    if isinstance(rows[0], (list, tuple)) and len(rows[0]) > 0 and isinstance(rows[0][0], (list, tuple, InlineKeyboardButton)):
        keyboard = [[_parse(b) for b in row] for row in rows]
        return InlineKeyboardMarkup(keyboard)
    elif isinstance(rows[0], list):
        keyboard = [[_parse(b) for b in row] for row in rows]
        return InlineKeyboardMarkup(keyboard)
    else:
        flat = [_parse(b) for b in rows]
        chunked = [flat[i:i + cols] for i in range(0, len(flat), cols)]
        return InlineKeyboardMarkup(chunked)


def menu(rows: List[Any], resize: bool = True, one_time: bool = False, cols: int = 2) -> ReplyKeyboardMarkup:
    """
    Creates a ReplyKeyboardMarkup in Pyrogram in one line.

    Example:
        menu([
            ["Profile 👤", "Settings ⚙️"],
            [("Share Phone 📱", "contact")]
        ])
    """
    if not rows:
        return ReplyKeyboardMarkup([], resize_keyboard=resize)

    def _parse(item):
        if isinstance(item, KeyboardButton):
            return item
        if isinstance(item, (tuple, list)):
            text = str(item[0])
            act = str(item[1]).lower() if len(item) > 1 else ""
            if act in ("contact", "phone"):
                return KeyboardButton(text=text, request_contact=True)
            elif act in ("location", "gps"):
                return KeyboardButton(text=text, request_location=True)
            return KeyboardButton(text=text)
        return KeyboardButton(text=str(item))

    if isinstance(rows[0], list):
        keyboard = [[_parse(b) for b in row] for row in rows]
    else:
        flat = [_parse(b) for b in rows]
        keyboard = [flat[i:i + cols] for i in range(0, len(flat), cols)]

    return ReplyKeyboardMarkup(keyboard, resize_keyboard=resize, one_time_keyboard=one_time)


def hide_menu() -> ReplyKeyboardRemove:
    """Removes reply keyboard in Pyrogram."""
    return ReplyKeyboardRemove()
