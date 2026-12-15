"""
fast_pyrogram.bot - High-speed Pyrogram wrapper with Roles, Protection, and 1-line polling.
"""
import asyncio
import json
import os
from typing import List, Union, Optional, Callable, Dict, Any, Set
from pyrogram import Client, filters, types
from pyrogram.enums import ParseMode

from .keyboards import ikb, menu, btn, hide_menu


class FastPyroBot(Client):
    """
    Super-simplified Pyrogram Client with built-in:
      - 3-tier Roles (Admin, Authorized, Guest)
      - Content protection (anti-screenshot, no forward, no save)
      - Channel-to-channel message copier
      - Auto-deleting messages
      - Zero-boilerplate bot.run()
    """
    def __init__(
        self,
        name: str = "fast_pyro_bot",
        api_id: Optional[int] = None,
        api_hash: Optional[str] = None,
        bot_token: Optional[str] = None,
        admin_ids: Optional[List[Union[int, str]]] = None,
        auth_file: str = "pyro_auth_users.json",
        parse_mode: ParseMode = ParseMode.HTML,
        **kwargs
    ):
        super().__init__(
            name=name,
            api_id=api_id,
            api_hash=api_hash,
            bot_token=bot_token,
            parse_mode=parse_mode,
            **kwargs
        )
        self.admin_ids: List[int] = [int(a) for a in (admin_ids or [])]
        self.auth_file: str = auth_file
        self.auth_ids: Set[int] = self._load_auth_users()
        self._command_menu: List[types.BotCommand] = []

    # -------------------------------------------------------------------------
    # USER ROLES & AUTHORIZATION
    # -------------------------------------------------------------------------
    def _load_auth_users(self) -> Set[int]:
        if os.path.exists(self.auth_file):
            try:
                with open(self.auth_file, "r", encoding="utf-8") as f:
                    return set(int(uid) for uid in json.load(f))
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
        self.auth_ids.add(int(user_id))
        self._save_auth_users()

    def remove_auth(self, user_id: Union[int, str]):
        self.auth_ids.discard(int(user_id))
        self._save_auth_users()

    def is_admin(self, user_id: Union[int, str]) -> bool:
        return int(user_id) in self.admin_ids

    def is_auth(self, user_id: Union[int, str]) -> bool:
        uid = int(user_id)
        return uid in self.admin_ids or uid in self.auth_ids

    def role(self, user_id: Union[int, str]) -> str:
        uid = int(user_id)
        if uid in self.admin_ids:
            return "admin"
        if uid in self.auth_ids:
            return "auth"
        return "guest"

    def admin(self, error: str = "⛔ Admin only."):
        def decorator(handler: Callable):
            async def wrapper(client, item, *args, **kwargs):
                uid = item.from_user.id
                if not self.is_admin(uid):
                    cid = item.chat.id if hasattr(item, "chat") else item.message.chat.id
                    await client.send_message(cid, error)
                    return
                return await handler(client, item, *args, **kwargs)
            return wrapper
        return decorator

    def auth(self, error: str = "🔒 Access Denied. Authorized members only."):
        def decorator(handler: Callable):
            async def wrapper(client, item, *args, **kwargs):
                uid = item.from_user.id
                if not self.is_auth(uid):
                    cid = item.chat.id if hasattr(item, "chat") else item.message.chat.id
                    await client.send_message(cid, error)
                    return
                return await handler(client, item, *args, **kwargs)
            return wrapper
        return decorator

    def guest(self, error: str = "ℹ️ You are already authorized."):
        def decorator(handler: Callable):
            async def wrapper(client, item, *args, **kwargs):
                uid = item.from_user.id
                if self.is_auth(uid):
                    cid = item.chat.id if hasattr(item, "chat") else item.message.chat.id
                    await client.send_message(cid, error)
                    return
                return await handler(client, item, *args, **kwargs)
            return wrapper
        return decorator

    # -------------------------------------------------------------------------
    # COMMANDS & EVENT ROUTING
    # -------------------------------------------------------------------------
    def cmd(self, commands: Union[str, List[str]], doc: Optional[str] = None):
        """
        Simple command registrar for Pyrogram.
        Example:
            @bot.cmd("start", doc="Start bot")
            async def on_start(client, msg): ...
        """
        cmds = [commands] if isinstance(commands, str) else commands
        if doc and cmds:
            for c in cmds:
                self._command_menu.append(types.BotCommand(c.lstrip("/"), doc))

        return self.on_message(filters.command(cmds))

    def click(self, pattern: Optional[str] = None):
        """
        Simple inline button click handler for Pyrogram.
        Example:
            @bot.click("like")
            async def on_like(client, call): ...
        """
        if pattern:
            return self.on_callback_query(filters.regex(f"^{pattern}"))
        return self.on_callback_query()

    def text(self, exact_text: Optional[str] = None):
        """
        Simple text message handler for Pyrogram.
        """
        if exact_text:
            return self.on_message(filters.text & filters.create(lambda _, __, m: m.text == exact_text))
        return self.on_message(filters.text)

    async def sync_menu(self):
        """Uploads registered commands to Telegram's menu bar."""
        if self._command_menu:
            await self.set_bot_commands(self._command_menu)

    # -------------------------------------------------------------------------
    # PROTECTED CONTENT (No screenshot, save, or forward)
    # -------------------------------------------------------------------------
    async def send_safe(
        self,
        chat_id: Union[int, str],
        text: Optional[str] = None,
        photo: Optional[Any] = None,
        video: Optional[Any] = None,
        doc: Optional[Any] = None,
        menu: Optional[Any] = None,
        caption: Optional[str] = None
    ) -> types.Message:
        """Sends content with protect_content=True."""
        if photo:
            return await self.send_photo(chat_id, photo, caption=caption or text, reply_markup=menu, protect_content=True)
        elif video:
            return await self.send_video(chat_id, video, caption=caption or text, reply_markup=menu, protect_content=True)
        elif doc:
            return await self.send_document(chat_id, doc, caption=caption or text, reply_markup=menu, protect_content=True)
        return await self.send_message(chat_id, text or "", reply_markup=menu, protect_content=True)

    # -------------------------------------------------------------------------
    # CHANNEL TO CHANNEL FORWARD / COPY
    # -------------------------------------------------------------------------
    async def copy_post(
        self,
        from_chat: Union[int, str],
        to_chat: Union[int, str],
        msg_id: int,
        protect: bool = False
    ) -> types.Message:
        """Copies post from Channel A to Channel B without watermark."""
        return await self.copy_message(chat_id=to_chat, from_chat_id=from_chat, message_id=msg_id, protect_content=protect)

    async def forward_post(
        self,
        from_chat: Union[int, str],
        to_chat: Union[int, str],
        msg_id: int,
        protect: bool = False
    ) -> types.Message:
        """Forwards post from Channel A to Channel B with watermark."""
        return await self.forward_messages(chat_id=to_chat, from_chat_id=from_chat, message_ids=msg_id, protect_content=protect)

    # -------------------------------------------------------------------------
    # ADMIN ALERTS & FORWARDING
    # -------------------------------------------------------------------------
    async def alert_admin(self, text: str, menu: Optional[Any] = None):
        for aid in self.admin_ids:
            try:
                await self.send_message(aid, text, reply_markup=menu)
            except Exception:
                pass

    async def to_admin(self, msg: types.Message, note: Optional[str] = None):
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
                await self.send_message(aid, info)
                await self.forward_messages(aid, msg.chat.id, msg.id)
            except Exception:
                pass

    # -------------------------------------------------------------------------
    # AUTO-DELETE / SELF-DESTRUCTING MESSAGES
    # -------------------------------------------------------------------------
    async def send_temp(self, chat_id: Union[int, str], text: str, sec: int = 5, menu: Optional[Any] = None) -> types.Message:
        msg = await self.send_message(chat_id, text, reply_markup=menu)

        async def _worker():
            await asyncio.sleep(sec)
            try:
                await self.delete_messages(chat_id, msg.id)
            except Exception:
                pass

        asyncio.create_task(_worker())
        return msg
