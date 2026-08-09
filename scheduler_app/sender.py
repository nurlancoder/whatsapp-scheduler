"""
sender.py
---------
WhatsApp Web üzərindən faktiki mesaj göndərilməsi.

QEYD: pywhatkit brauzerdə web.whatsapp.com açır, müəyyən müddət gözləyir
(WhatsApp Web-in söhbəti yükləməsi üçün) və sonra Enter düyməsini simulyasiya
edərək mesajı göndərir (pyautogui vasitəsilə). Bunun üçün:
  * Kompüterdə WhatsApp Web-ə artıq daxil olunmuş olmalı (QR kod skan edilmiş).
  * Mesaj göndərilən zaman kompüter kilidli olmamalı və klaviatura/siçan
    başqa proqram tərəfindən istifadə olunmamalıdır (pyautogui fiziki olaraq
    klaviaturaya "toxunur").
"""

import logging

logger = logging.getLogger("whatsapp_scheduler")


class SendError(Exception):
    pass


def send_now(phone: str, message: str, is_group: bool = False, wait_time: int = 25) -> None:
    """
    Mesajı DƏRHAL göndərir (artıq vaxtı çatmış işlər üçün istifadə olunur).
    
    Düzəliş: `sendwhatmsg_instantly` funksiyası bəzi hallarda Enter düyməsini
    düzgün basmır. Bu problemi həll etmək üçün əlavə olaraq `pyautogui` ilə
    əl ilə Enter basırıq.

    `pywhatkit` qəsdən burada, funksiya daxilində import olunur (modulun
    başında yox). Səbəb: pywhatkit import olunarkən pyautogui/mouseinfo
    vasitəsilə ekrana (DISPLAY) qoşulmağa çalışır. Əgər bu, modulun ən
    başında olsaydı, ekransız mühitlərdə (məs. testlər, CI, server) tətbiqin
    özü belə açıla bilməzdi. Beləliklə xəta yalnız faktiki göndərmə anında,
    aydın bir mesajla göstərilir.
    """
    try:
        import pywhatkit
        import pyautogui
        import time
    except ImportError as exc:
        raise SendError(
            "pywhatkit/pyautogui kitabxanası tapılmadı. 'pip install -r requirements.txt' icra edin."
        ) from exc
    except Exception as exc:
        raise SendError(
            f"pywhatkit yüklənərkən xəta: {exc}. Bu, adətən ekran (DISPLAY) "
            "olmayan mühitlərdə baş verir - proqram real masaüstü mühitində işə salınmalıdır."
        ) from exc

    try:
        if is_group:
            pywhatkit.sendwhatmsg_to_group_instantly(
                group_id=phone,
                message=message,
                wait_time=wait_time,
                tab_close=True,
            )
        else:
            pywhatkit.sendwhatmsg_instantly(
                phone_no=phone,
                message=message,
                wait_time=wait_time,
                tab_close=True,
                close_time=3,
            )
        
        # Əlavə: pywhatkit-in Enter düyməsini düzgün basmaması halına qarşı
        # əlavə olaraq pyautogui ilə əl ilə Enter basırıq
        time.sleep(2)  # Mesajın input qutusuna yazılmasını gözləyirik
        pyautogui.press('enter')
        time.sleep(1)  # Göndərilmənin başa çatmasını gözləyirik
        
        logger.info("Mesaj uğurla göndərildi -> %s", phone)
    except Exception as exc:  # pywhatkit bir çox fərqli xəta növü ata bilir
        logger.exception("Mesaj göndərilərkən xəta baş verdi -> %s", phone)
        raise SendError(str(exc)) from exc
