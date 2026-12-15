"""
bot_builder.plans - Time-based plan validity & authentication manager.
Supports fixed-duration plans (days/hours), lifetime plans, and auto-expiry checks.
"""
import json
import os
import time
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Tuple, List


class PlanManager:
    """Manages user subscription plans and time validity in JSON."""

    def __init__(self, file_path: str = "plans.json"):
        self.file_path = file_path
        self.data: Dict[str, Dict[str, Any]] = self._load()

    def _load(self) -> Dict[str, Dict[str, Any]]:
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                pass
        return {}

    def _save(self):
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)

    def grant_plan(
        self,
        user_id: int,
        days: float,
        plan_name: Optional[str] = None,
        granted_by: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Grants or extends a user's plan.
        days <= 0 means Lifetime access.
        If user already has remaining valid time, extends from their current expiry.
        """
        uid = str(user_id)
        now = time.time()

        if days == 0:
            expires_at = 0  # 0 indicates Lifetime
            label = plan_name or "Lifetime"
        else:
            existing = self.data.get(uid, {})
            base_time = max(now, existing.get("expires_at", 0) or 0)
            expires_at = (now + days * 86400) if days < 0 else (base_time + days * 86400)
            label = plan_name or f"{int(days) if days == int(days) else days} Days"

        record = {
            "user_id": int(user_id),
            "plan_name": label,
            "granted_at": now,
            "expires_at": expires_at,
            "granted_by": granted_by,
        }
        self.data[uid] = record
        self._save()
        return record

    def revoke_plan(self, user_id: int) -> bool:
        """Revokes a user's plan immediately."""
        uid = str(user_id)
        if uid in self.data:
            del self.data[uid]
            self._save()
            return True
        return False

    def get_plan(self, user_id: int) -> Optional[Dict[str, Any]]:
        return self.data.get(str(user_id))

    def is_valid(self, user_id: int, admin_ids: Optional[List[int]] = None) -> Tuple[bool, str]:
        """
        Checks if a user currently has a valid plan.
        Returns (is_valid: bool, status_text: str).
        """
        if admin_ids and int(user_id) in admin_ids:
            return True, "👑 Admin (Unlimited Validity)"

        rec = self.get_plan(user_id)
        if not rec:
            return False, "❌ No active plan."

        exp = rec.get("expires_at", 0)
        if exp == 0:
            return True, f"♾️ {rec.get('plan_name', 'Lifetime')} (Never Expires)"

        now = time.time()
        remaining = exp - now
        if remaining <= 0:
            exp_date = datetime.fromtimestamp(exp, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            return False, f"⌛ Plan expired on {exp_date}"

        days = int(remaining // 86400)
        hours = int((remaining % 86400) // 3600)
        mins = int((remaining % 3600) // 60)
        exp_date = datetime.fromtimestamp(exp, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        return True, (
            f"✅ Active: <b>{rec.get('plan_name')}</b>\n"
            f"⏳ Remaining: <b>{days}d {hours}h {mins}m</b>\n"
            f"📅 Expires: <code>{exp_date}</code>"
        )

    def list_all(self) -> List[Dict[str, Any]]:
        return list(self.data.values())
