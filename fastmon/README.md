# 🍃 fastmon - Fast MongoDB Helper for Telegram Bots & Python

Lightweight wrapper around **PyMongo** (Sync) and **Motor** (Async) designed to make database operations instant and effortless.

---

## ⚡ Synchronous Usage (`FastMon`)

Ideal for `fasttg` (TeleBot):

```python
from fastmon import FastMon

db = FastMon("mongodb://localhost:27017", db_name="my_bot")

# 1. User Management
db.user.add(123456, name="Alice", username="alice_tg", role="auth")
user = db.user.get(123456)
total_users = db.user.count()
user_ids = db.user.all_ids() # Broadcast list in 1 line!

# Roles & Bans
db.user.set_role(123456, "admin")
db.user.ban(123456, reason="Spam")
is_banned = db.user.is_banned(123456)

# 2. Custom Collections (1-Line CRUD)
db.col("products").set("prod_1", title="Python Course", price=49)
item = db.col("products").get("prod_1")
db.col("products").inc("prod_1", views=1)
items = db.col("products").find(limit=10, sort_by="price")

# 3. Key-Value Store
db.kv.set_val("bot_active", True)
is_active = db.kv.get_val("bot_active", default=True)
```

---

## ⚡ Asynchronous Usage (`FastAsyncMon`)

Ideal for `fast_aiogram` (Aiogram 3) & `fast_pyrogram` (Pyrogram):

```python
from fastmon import FastAsyncMon

db = FastAsyncMon("mongodb://localhost:27017", db_name="my_bot")

# In async handlers:
await db.user.add(msg.from_user.id, name=msg.from_user.first_name)
user = await db.user.get(msg.from_user.id)
user_ids = await db.user.all_ids()

# Custom collection:
await db.col("orders").set(order_id, status="completed")
```

---

## 📋 Complete API Reference

| Category | Method | Description |
|---|---|---|
| **Users** | `db.user.add(id, name=..., **extra)` | Upserts user record |
| | `db.user.get(id)` | Retrieves user dict |
| | `db.user.all_ids()` | Returns list of all user IDs |
| | `db.user.count()` | Returns count of registered users |
| | `db.user.set_role(id, "admin"|"auth"|"guest")` | Changes user role |
| | `db.user.is_admin(id)` / `is_auth(id)` | Checks user permission |
| | `db.user.ban(id)` / `unban(id)` / `is_banned(id)` | User ban management |
| **Collections** | `db.col("name").set(id, **fields)` | Upserts document by `_id` |
| | `db.col("name").get(id)` | Gets document by `_id` |
| | `db.col("name").update(id, **fields)` | Updates specific fields |
| | `db.col("name").inc(id, field=1)` | Atomically increments numeric values |
| | `db.col("name").delete(id)` | Deletes document by `_id` |
| | `db.col("name").find(**query)` | Finds documents matching query |
| **Key-Value** | `db.kv.set_val(key, value)` | Saves arbitrary configuration setting |
| | `db.kv.get_val(key, default)` | Reads configuration setting |
