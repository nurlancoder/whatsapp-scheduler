"""
validators.py
-------------
Giriş sahələrinin (telefon, tarix, saat, mesaj) doğrulanması üçün funksiyalar.
Orijinal layihədə demək olar heç bir doğrulama yox idi - bu, ən çox xəta yaradan
yerlərdən biri idi (məs. səhv formatlı tarix proqramı sükutla çökürdü).
"""

import re
from datetime import datetime

PHONE_REGEX = re.compile(r"^\+\d{7,15}$")


class ValidationError(Exception):
    """İstifadəçi girişində problem olduğunu bildirən xəta."""
    pass


def normalize_phone(phone: str, default_country_code: str = "+994") -> str:
    """
    Telefon nömrəsini beynəlxalq formata (+ ilə başlayan) çevirir.
    Boşluqları, tire və mötərizələri təmizləyir.
    """
    if not phone:
        raise ValidationError("Telefon nömrəsi boş ola bilməz.")

    cleaned = re.sub(r"[\s\-\(\)]", "", phone.strip())

    if not cleaned.startswith("+"):
        # 0 ilə başlayan yerli formatı da dəstəklə (məs: 050... -> +99450...)
        cleaned = cleaned.lstrip("0")
        cleaned = default_country_code + cleaned

    if not PHONE_REGEX.match(cleaned):
        raise ValidationError(
            f"Telefon nömrəsi düzgün deyil: '{phone}'. "
            "Format: +994501234567 kimi olmalıdır (7-15 rəqəm, '+' ilə başlamalı)."
        )
    return cleaned


def validate_message(message: str) -> str:
    message = message.strip()
    if not message:
        raise ValidationError("Mesaj mətni boş ola bilməz.")
    if len(message) > 4000:
        raise ValidationError("Mesaj çox uzundur (maksimum 4000 simvol).")
    return message


def validate_date(date_str: str) -> str:
    date_str = date_str.strip()
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise ValidationError(
            f"Tarix formatı yanlışdır: '{date_str}'. Format: YYYY-MM-DD (məs: 2026-08-15)."
        )
    return date_str


def validate_time(time_str: str) -> str:
    time_str = time_str.strip()
    try:
        datetime.strptime(time_str, "%H:%M")
    except ValueError:
        raise ValidationError(
            f"Saat formatı yanlışdır: '{time_str}'. Format: HH:MM (məs: 14:30)."
        )
    return time_str


def validate_future(dt_str: str, min_lead_minutes: int = 1) -> datetime:
    """
    Verilmiş 'YYYY-MM-DD HH:MM' vaxtının indiki vaxtdan ən az `min_lead_minutes`
    dəqiqə sonra olduğunu yoxlayır. Olmasa xəta atır (səssizcə keçmişə
    planlaşdırmağın qarşısını alır).
    """
    from datetime import timedelta

    dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    if dt < datetime.now() + timedelta(minutes=min_lead_minutes):
        raise ValidationError(
            "Seçilmiş tarix/saat keçmişdədir və ya çox yaxındır. "
            f"Zəhmət olmasa ən azı {min_lead_minutes} dəqiqə sonrası üçün bir vaxt seçin."
        )
    return dt
