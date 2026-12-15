"""
fastmon.async_db - Fast asynchronous MongoDB manager using Motor.
"""
from typing import List, Dict, Any, Optional, Union
from motor.motor_asyncio import AsyncIOMotorClient
from pymongo import ReturnDocument


class AsyncCollection:
    """Async wrapper for any MongoDB collection providing 1-line async CRUD."""
    def __init__(self, raw_col):
        self.raw = raw_col

    async def set(self, doc_id: Union[int, str], **fields) -> Dict[str, Any]:
        """Insert or update a document by ID."""
        return await self.raw.find_one_and_update(
            {"_id": doc_id},
            {"$set": fields},
            upsert=True,
            return_document=ReturnDocument.AFTER
        )

    async def get(self, doc_id: Union[int, str], default: Any = None) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        doc = await self.raw.find_one({"_id": doc_id})
        return doc if doc is not None else default

    async def update(self, doc_id: Union[int, str], **fields) -> bool:
        """Update specific fields."""
        res = await self.raw.update_one({"_id": doc_id}, {"$set": fields})
        return res.modified_count > 0

    async def inc(self, doc_id: Union[int, str], **field_increments) -> Dict[str, Any]:
        """Increment numeric values."""
        return await self.raw.find_one_and_update(
            {"_id": doc_id},
            {"$inc": field_increments},
            upsert=True,
            return_document=ReturnDocument.AFTER
        )

    async def delete(self, doc_id: Union[int, str]) -> bool:
        """Delete a document by ID."""
        res = await self.raw.delete_one({"_id": doc_id})
        return res.deleted_count > 0

    async def exists(self, doc_id: Union[int, str]) -> bool:
        """Check if ID exists."""
        return await self.raw.count_documents({"_id": doc_id}, limit=1) > 0

    async def find(self, limit: int = 0, sort_by: Optional[str] = None, ascending: bool = True, **query) -> List[Dict[str, Any]]:
        """Find documents matching query."""
        cursor = self.raw.find(query)
        if sort_by:
            direction = 1 if ascending else -1
            cursor = cursor.sort(sort_by, direction)
        if limit > 0:
            cursor = cursor.limit(limit)
        return await cursor.to_list(length=None)

    async def count(self, **query) -> int:
        """Count documents matching query."""
        return await self.raw.count_documents(query)

    async def all_ids(self, id_field: str = "_id") -> List[Any]:
        """Get list of all document IDs."""
        cursor = self.raw.find({}, {id_field: 1})
        docs = await cursor.to_list(length=None)
        return [doc[id_field] for doc in docs]


class AsyncUserHelper(AsyncCollection):
    """Specialized async helper for Telegram Bot user management."""
    async def add(self, user_id: int, name: str = "", username: str = "", role: str = "guest", **extra) -> Dict[str, Any]:
        data = {
            "name": name,
            "username": username,
            "role": role,
            **extra
        }
        return await self.set(user_id, **data)

    async def is_auth(self, user_id: int) -> bool:
        doc = await self.get(user_id)
        return doc.get("role") in ("admin", "auth") if doc else False

    async def is_admin(self, user_id: int) -> bool:
        doc = await self.get(user_id)
        return doc.get("role") == "admin" if doc else False

    async def set_role(self, user_id: int, role: str):
        await self.update(user_id, role=role)

    async def ban(self, user_id: int, reason: str = ""):
        await self.update(user_id, banned=True, ban_reason=reason)

    async def unban(self, user_id: int):
        await self.update(user_id, banned=False, ban_reason="")

    async def is_banned(self, user_id: int) -> bool:
        doc = await self.get(user_id)
        return bool(doc.get("banned", False)) if doc else False


class AsyncKVHelper(AsyncCollection):
    """Async Key-Value store helper."""
    async def set_val(self, key: str, value: Any):
        await self.set(key, val=value)

    async def get_val(self, key: str, default: Any = None) -> Any:
        doc = await self.get(key)
        return doc.get("val", default) if doc else default


class FastAsyncMon:
    """
    Super-fast Asynchronous MongoDB client (for Aiogram 3 & Pyrogram).
    
    Usage:
        db = FastAsyncMon("mongodb://localhost:27017", db_name="my_bot")
        
        # User operations:
        await db.user.add(12345, name="John", username="john_doe")
        u = await db.user.get(12345)
        all_ids = await db.user.all_ids()  # broadcast ready!
        
        # Custom collection:
        await db.col("orders").set(101, item="Laptop", price=999)
        order = await db.col("orders").get(101)
    """
    def __init__(self, uri: str = "mongodb://localhost:27017", db_name: str = "tg_bot", **kwargs):
        self.client = AsyncIOMotorClient(uri, **kwargs)
        self.db = self.client[db_name]
        self.user = AsyncUserHelper(self.db["users"])
        self.kv = AsyncKVHelper(self.db["key_value"])
        self._collections: Dict[str, AsyncCollection] = {}

    def col(self, name: str) -> AsyncCollection:
        """Access any collection with 1-line async CRUD methods."""
        if name not in self._collections:
            self._collections[name] = AsyncCollection(self.db[name])
        return self._collections[name]

    async def ping(self) -> bool:
        try:
            await self.client.admin.command('ping')
            return True
        except Exception:
            return False


# Convenient alias
FastAioMon = FastAsyncMon
