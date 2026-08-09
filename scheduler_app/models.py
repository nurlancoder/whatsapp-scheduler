"""
models.py
---------
Proqramda istifadə olunan məlumat modelləri.
"""

from dataclasses import dataclass, asdict, field
from datetime import datetime
import uuid


@dataclass
class ScheduledMessage:
    """Zamanlanmış bir WhatsApp mesajını təmsil edir."""

    phone: str
    message: str
    send_datetime: str  # ISO format: "YYYY-MM-DD HH:MM"
    status: str = "pending"          # pending | sent | failed | cancelled
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    error_message: str = ""
    is_group: bool = False

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(data: dict) -> "ScheduledMessage":
        return ScheduledMessage(
            phone=data.get("phone", ""),
            message=data.get("message", ""),
            send_datetime=data.get("send_datetime", ""),
            status=data.get("status", "pending"),
            id=data.get("id", uuid.uuid4().hex[:8]),
            created_at=data.get("created_at", ""),
            error_message=data.get("error_message", ""),
            is_group=data.get("is_group", False),
        )

    def target_dt(self) -> datetime:
        return datetime.strptime(self.send_datetime, "%Y-%m-%d %H:%M")
