"""
fastmon - Ultra-fast MongoDB management for Telegram Bots & Python apps.
Supports both synchronous (PyMongo) and asynchronous (Motor) operations.
"""
from .sync_db import FastMon
from .async_db import FastAsyncMon, FastAioMon

__all__ = [
    "FastMon",
    "FastAsyncMon",
    "FastAioMon",
]
