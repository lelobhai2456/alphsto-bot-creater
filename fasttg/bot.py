"""
fasttg.bot - Simple and powerful FastBot engine with Roles, Protection, and Channel routing.
"""
import json
import os
import time
import threading
from typing import List, Union, Optional, Callable, Dict, Any, Set
import telebot
from telebot import types
from telebot.apihelper import ApiTelegramException

from .keyboards import ikb, menu, btn, hide_menu
from .flow import Conversation


class FastBot(telebot.TeleBot):
    """
    Super-simplified Telegram Bot with:
      - Built-in Roles: Admin, Authorized User, Unauthorized/Guest
      - Protected Content (Anti-screenshot, forward, & save)
      - Channel-to-Channel post copier & forwarder
      - Instant multi-step conversations (bot.ask)
      - Self-destructing messages (bot.send_temp)
    """
    def __init__(
        self,
        token: str,
        admin_ids: Optional[List[Union[int, str]]] = None,
        auth_file: str = "auth_users.json",
        parse_mode: str = "HTML",
        **kwargs
    ):
        super().__init__(token, parse_mode=parse_mode, **kwargs)
        self.admin_ids: List[int] = [int(a) for a in (admin_ids or [])]
        self.auth_file: str = auth_file
        self.auth_ids: Set[int] = self._load_auth_users()
        self._command_menu: List[types.BotCommand] = []
        self.flow = Conversation(self)

    # -------------------------------------------------------------------------
    # USER ROLES & AUTHORIZATION
    # -------------------------------------------------------------------------
    def _load_auth_users(self) -> Set[int]:
        if os.path.exists(self.auth_file):
            try:
                with open(self.auth_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return set(int(uid) for uid in data)
            except Exception:
                pass
        return set()

    def _save_auth_users(self):
        try:
            with open(self.auth_file, "w", encoding="utf-8") as f:
                json.dump(list(self.auth_ids), f)
        except Exception:
            pass

    def add_auth(self, user_id: Union[int, str]):
        """Adds a user to the authorized list."""
        self.auth_ids.add(int(user_id))
        self._save_auth_users()

    def remove_auth(self, user_id: Union[int, str]):
        """Removes a user from the authorized list."""
        self.auth_ids.discard(int(user_id))
        self._save_auth_users()

    def is_admin(self, user_id: Union[int, str]) -> bool:
        """Check if user is Admin."""
        return int(user_id) in self.admin_ids

    def is_auth(self, user_id: Union[int, str]) -> bool:
        """Check if user is Authorized (Admins are automatically authorized)."""
        uid = int(user_id)
        return uid in self.admin_ids or uid in self.auth_ids

    def role(self, user_id: Union[int, str]) -> str:
        """Returns 'admin', 'auth', or 'guest' (unauthorized)."""
        uid = int(user_id)
        if uid in self.admin_ids:
            return "admin"
        if uid in self.auth_ids:
            return "auth"
        return "guest"

    # --- Role Decorators ---
    def admin(self, error: str = "⛔ Admin only."):
        """Decorator: Restrict command to Admins only."""
        def decorator(handler: Callable):
            def wrapper(item, *args, **kwargs):
                uid = item.from_user.id
                if not self.is_admin(uid):
                    cid = item.chat.id if hasattr(item, 'chat') else item.message.chat.id
                    self.send_message(cid, error)
                    return
                return handler(item, *args, **kwargs)
            return wrapper
        return decorator

    def auth(self, error: str = "🔒 Access Denied. You are an unauthorized user."):
        """Decorator: Restrict command to Authorized Users & Admins only."""
        def decorator(handler: Callable):
            def wrapper(item, *args, **kwargs):
                uid = item.from_user.id
                if not self.is_auth(uid):
                    cid = item.chat.id if hasattr(item, 'chat') else item.message.chat.id
                    self.send_message(cid, error)
                    return
                return handler(item, *args, **kwargs)
            return wrapper
        return decorator

    def guest(self, error: str = "ℹ️ You are already an authorized user."):
        """Decorator: Restrict to Unauthorized / Guest users only."""
        def decorator(handler: Callable):
            def wrapper(item, *args, **kwargs):
                uid = item.from_user.id
                if self.is_auth(uid):
                    cid = item.chat.id if hasattr(item, 'chat') else item.message.chat.id
                    self.send_message(cid, error)
                    return
                return handler(item, *args, **kwargs)
            return wrapper
        return decorator

    # -------------------------------------------------------------------------
    # COMMANDS & HANDLERS
    # -------------------------------------------------------------------------
    def cmd(self, commands: Union[str, List[str]], doc: Optional[str] = None):
        """
        Simple command registrar.
        Example:
            @bot.cmd("start", doc="Start the bot")
            def on_start(msg): ...
        """
        cmds = [commands] if isinstance(commands, str) else commands
        if doc and cmds:
            for c in cmds:
                self._command_menu.append(types.BotCommand(c.lstrip("/"), doc))
        return self.message_handler(commands=cmds)

    def click(self, pattern: Optional[str] = None):
        """
        Simple inline button click handler.
        Example:
            @bot.click("like")
            def on_like(call): ...
        """
        if pattern:
            return self.callback_query_handler(func=lambda c: c.data == pattern or c.data.startswith(pattern))
        return self.callback_query_handler(func=lambda c: True)

    def text(self, exact_text: Optional[str] = None):
        """
        Simple text message handler.
        Example:
            @bot.text("Help ❓")
            def on_help(msg): ...
        """
        if exact_text:
            return self.message_handler(func=lambda m: m.text == exact_text)
        return self.message_handler(func=lambda m: bool(m.text))

    def sync_menu(self):
        """Uploads registered commands to Telegram's bottom menu bar."""
        if self._command_menu:
            self.set_my_commands(self._command_menu)

    # -------------------------------------------------------------------------
    # PROTECTED CONTENT (No Forward, Screenshot, or Save)
    # -------------------------------------------------------------------------
    def send_safe(
        self,
        chat_id: Union[int, str],
        text: Optional[str] = None,
        photo: Optional[Any] = None,
        video: Optional[Any] = None,
        doc: Optional[Any] = None,
        menu: Optional[Any] = None,
        caption: Optional[str] = None
    ) -> types.Message:
        """
        Sends message/photo/file with protect_content=True.
        Stops screenshots, forwarding, and saving.
        """
        if photo:
            return self.send_photo(chat_id, photo, caption=caption or text, reply_markup=menu, protect_content=True)
        elif video:
            return self.send_video(chat_id, video, caption=caption or text, reply_markup=menu, protect_content=True)
        elif doc:
            return self.send_document(chat_id, doc, caption=caption or text, reply_markup=menu, protect_content=True)
        else:
            return self.send_message(chat_id, text or "", reply_markup=menu, protect_content=True)

    # Easy alias
    protect = send_safe

    # -------------------------------------------------------------------------
    # CHANNEL TO CHANNEL FORWARD / COPY
    # -------------------------------------------------------------------------
    def copy_post(
        self,
        from_chat: Union[int, str],
        to_chat: Union[int, str],
        msg_id: int,
        protect: bool = False
    ) -> types.Message:
        """Copies post from Channel A to Channel B without watermark."""
        return self.copy_message(chat_id=to_chat, from_chat_id=from_chat, message_id=msg_id, protect_content=protect)

    def forward_post(
        self,
        from_chat: Union[int, str],
        to_chat: Union[int, str],
        msg_id: int,
        protect: bool = False
    ) -> types.Message:
        """Forwards post from Channel A to Channel B with watermark."""
        return self.forward_message(chat_id=to_chat, from_chat_id=from_chat, message_id=msg_id, protect_content=protect)

    # -------------------------------------------------------------------------
    # ADMIN ALERTS & FORWARDING
    # -------------------------------------------------------------------------
    def alert_admin(self, text: str, menu: Optional[Any] = None):
        """Sends an instant message to all admins."""
        for aid in self.admin_ids:
            try:
                self.send_message(aid, text, reply_markup=menu)
            except Exception:
                pass

    def to_admin(self, msg: types.Message, note: Optional[str] = None):
        """Forwards a user's message to all admins with user metadata."""
        u = msg.from_user
        info = (
            f"👤 <b>New Message from User</b>\n"
            f"• <b>Name:</b> {u.first_name} {u.last_name or ''}\n"
            f"• <b>ID:</b> <code>{u.id}</code>\n"
            f"• <b>Username:</b> @{u.username or 'None'}\n"
        )
        if note:
            info += f"• <b>Note:</b> {note}\n"

        for aid in self.admin_ids:
            try:
                self.send_message(aid, info)
                self.forward_message(aid, msg.chat.id, msg.message_id)
            except Exception:
                pass

    # -------------------------------------------------------------------------
    # CONVERSATIONS (Step-by-Step Forms)
    # -------------------------------------------------------------------------
    def ask(self, sent_msg: types.Message, steps: List[Callable], ctx: Optional[Dict] = None):
        """
        Starts a step-by-step conversation.
        Example:
            sent = bot.send_message(chat_id, "What is your name?")
            bot.ask(sent, [get_name, get_age])
        """
        self.flow.start(sent_msg, steps, context=ctx)

    # -------------------------------------------------------------------------
    # AUTO-DELETE / SELF-DESTRUCTING MESSAGES
    # -------------------------------------------------------------------------
    def send_temp(self, chat_id: Union[int, str], text: str, sec: int = 5, menu: Optional[Any] = None) -> types.Message:
        """Sends a message that automatically deletes after `sec` seconds."""
        msg = self.send_message(chat_id, text, reply_markup=menu)

        def _worker():
            time.sleep(sec)
            try:
                self.delete_message(chat_id, msg.message_id)
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()
        return msg
