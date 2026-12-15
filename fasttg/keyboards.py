"""
fasttg.keyboards - Ultra simple keyboard creators.
"""
from typing import List, Any
from telebot import types


def btn(text: str, action: str = "") -> types.InlineKeyboardButton:
    """
    Creates a single inline button.
    If action starts with http://, https://, or t.me/ -> creates a Redirect Link.
    Otherwise -> creates a Callback button.
    """
    action = action or text
    if action.startswith(("http://", "https://", "t.me/")):
        return types.InlineKeyboardButton(text=text, url=action)
    elif action.startswith("webapp:"):
        return types.InlineKeyboardButton(text=text, web_app=types.WebAppInfo(url=action[7:]))
    return types.InlineKeyboardButton(text=text, callback_data=action)


def ikb(rows: List[Any], cols: int = 2) -> types.InlineKeyboardMarkup:
    """
    Creates an Inline Keyboard (Buttons attached directly under message).

    Example 1 (Matrix / Rows):
        ikb([
            [("👍 Like", "like"), ("👎 Dislike", "dislike")],
            [("Visit Website 🌐", "https://google.com")]
        ])

    Example 2 (Flat List with auto columns):
        ikb([("1", "1"), ("2", "2"), ("3", "3"), ("4", "4")], cols=2)
    """
    markup = types.InlineKeyboardMarkup()
    if not rows:
        return markup

    def _parse(item):
        if isinstance(item, types.InlineKeyboardButton):
            return item
        if isinstance(item, (tuple, list)):
            t = str(item[0])
            a = str(item[1]) if len(item) > 1 else t
            return btn(t, a)
        return btn(str(item), str(item))

    # Check if nested rows
    if isinstance(rows[0], (list, tuple)) and len(rows[0]) > 0 and isinstance(rows[0][0], (list, tuple, types.InlineKeyboardButton)):
        for row in rows:
            markup.row(*[_parse(b) for b in row])
    elif isinstance(rows[0], list):
        for row in rows:
            markup.row(*[_parse(b) for b in row])
    else:
        # Flat list
        markup.add(*[_parse(b) for b in rows], row_width=cols)

    return markup


# Easy alias for ikb
inline = ikb


def menu(rows: List[Any], resize: bool = True, one_time: bool = False, cols: int = 2) -> types.ReplyKeyboardMarkup:
    """
    Creates a normal Reply Keyboard (Menu buttons at bottom of screen).

    Example:
        menu([
            ["Profile 👤", "Settings ⚙️"],
            [("Share Phone 📱", "contact"), ("Share GPS 📍", "location")]
        ])
    """
    markup = types.ReplyKeyboardMarkup(resize_keyboard=resize, one_time_keyboard=one_time, row_width=cols)
    if not rows:
        return markup

    def _parse(item):
        if isinstance(item, types.KeyboardButton):
            return item
        if isinstance(item, (tuple, list)):
            text = str(item[0])
            act = str(item[1]).lower() if len(item) > 1 else ""
            if act in ("contact", "phone"):
                return types.KeyboardButton(text=text, request_contact=True)
            elif act in ("location", "gps"):
                return types.KeyboardButton(text=text, request_location=True)
            return types.KeyboardButton(text=text)
        return types.KeyboardButton(text=str(item))

    if isinstance(rows[0], list):
        for row in rows:
            markup.row(*[_parse(b) for b in row])
    else:
        markup.add(*[_parse(b) for b in rows], row_width=cols)

    return markup


# Easy alias for menu
rkb = menu


def hide_menu() -> types.ReplyKeyboardRemove:
    """Hides the reply keyboard menu."""
    return types.ReplyKeyboardRemove()
