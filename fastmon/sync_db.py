"""
fastmon.sync_db - Fast synchronous MongoDB manager using PyMongo.
"""
from typing import List, Dict, Any, Optional, Union
from pymongo import MongoClient, ReturnDocument


class SyncCollection:
    """Wrapper for any MongoDB collection providing 1-line CRUD."""
    def __init__(self, raw_col):
        self.raw = raw_col

    def set(self, doc_id: Union[int, str], **fields) -> Dict[str, Any]:
        """Insert or update a document by ID."""
        return self.raw.find_one_and_update(
            {"_id": doc_id},
            {"$set": fields},
            upsert=True,
            return_document=ReturnDocument.AFTER
        )

    def get(self, doc_id: Union[int, str], default: Any = None) -> Optional[Dict[str, Any]]:
        """Get a document by ID."""
        doc = self.raw.find_one({"_id": doc_id})
        return doc if doc is not None else default

    def update(self, doc_id: Union[int, str], **fields) -> bool:
        """Update specific fields."""
        res = self.raw.update_one({"_id": doc_id}, {"$set": fields})
        return res.modified_count > 0

    def inc(self, doc_id: Union[int, str], **field_increments) -> Dict[str, Any]:
        """Increment numeric values (e.g. balance=10, points=1)."""
        return self.raw.find_one_and_update(
            {"_id": doc_id},
            {"$inc": field_increments},
            upsert=True,
            return_document=ReturnDocument.AFTER
        )

    def delete(self, doc_id: Union[int, str]) -> bool:
        """Delete a document by ID."""
        res = self.raw.delete_one({"_id": doc_id})
        return res.deleted_count > 0

    def exists(self, doc_id: Union[int, str]) -> bool:
        """Check if ID exists."""
        return self.raw.count_documents({"_id": doc_id}, limit=1) > 0

    def find(self, limit: int = 0, sort_by: Optional[str] = None, ascending: bool = True, **query) -> List[Dict[str, Any]]:
        """Find documents matching query."""
        cursor = self.raw.find(query)
        if sort_by:
            direction = 1 if ascending else -1
            cursor = cursor.sort(sort_by, direction)
        if limit > 0:
            cursor = cursor.limit(limit)
        return list(cursor)

    def count(self, **query) -> int:
        """Count documents matching query."""
        return self.raw.count_documents(query)

    def all_ids(self, id_field: str = "_id") -> List[Any]:
        """Get list of all document IDs."""
        return [doc[id_field] for doc in self.raw.find({}, {id_field: 1})]


class SyncUserHelper(SyncCollection):
    """Specialized helper for Telegram Bot user management."""
    def add(self, user_id: int, name: str = "", username: str = "", role: str = "guest", **extra) -> Dict[str, Any]:
        """Registers or updates a user profile."""
        data = {
            "name": name,
            "username": username,
            "role": role,
            **extra
        }
        return self.set(user_id, **data)

    def is_auth(self, user_id: int) -> bool:
        doc = self.get(user_id)
        return doc.get("role") in ("admin", "auth") if doc else False

    def is_admin(self, user_id: int) -> bool:
        doc = self.get(user_id)
        return doc.get("role") == "admin" if doc else False

    def set_role(self, user_id: int, role: str):
        self.update(user_id, role=role)

    def ban(self, user_id: int, reason: str = ""):
        self.update(user_id, banned=True, ban_reason=reason)

    def unban(self, user_id: int):
        self.update(user_id, banned=False, ban_reason="")

    def is_banned(self, user_id: int) -> bool:
        doc = self.get(user_id)
        return bool(doc.get("banned", False)) if doc else False


class SyncKVHelper(SyncCollection):
    """Key-Value store helper."""
    def set_val(self, key: str, value: Any):
        self.set(key, val=value)

    def get_val(self, key: str, default: Any = None) -> Any:
        doc = self.get(key)
        return doc.get("val", default) if doc else default


class FastMon:
    """
    Super-fast Synchronous MongoDB client.
    
    Usage:
        db = FastMon("mongodb://localhost:27017", db_name="my_bot")
        
        # User operations:
        db.user.add(12345, name="John", username="john_doe")
        u = db.user.get(12345)
        all_ids = db.user.all_ids()  # perfect for broadcast!
        
        # Custom collection:
        db.col("orders").set(101, item="Laptop", price=999)
        order = db.col("orders").get(101)
        
        # Key-Value store:
        db.kv.set_val("maintenance", True)
    """
    def __init__(self, uri: str = "mongodb://localhost:27017", db_name: str = "tg_bot", **kwargs):
        self.client = MongoClient(uri, **kwargs)
        self.db = self.client[db_name]
        self.user = SyncUserHelper(self.db["users"])
        self.kv = SyncKVHelper(self.db["key_value"])
        self._collections: Dict[str, SyncCollection] = {}

    def col(self, name: str) -> SyncCollection:
        """Access any collection with 1-line CRUD methods."""
        if name not in self._collections:
            self._collections[name] = SyncCollection(self.db[name])
        return self._collections[name]

    def ping(self) -> bool:
        """Check if connection to MongoDB is healthy."""
        try:
            self.client.admin.command('ping')
            return True
        except Exception:
            return False
