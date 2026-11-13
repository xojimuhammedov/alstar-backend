"""Optional Telegram alert for new leads (the reference backend used a Telegram bot too).

Enabled only when TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are set. A failure is
logged and swallowed: the lead is already saved and visible in the admin.
"""

from __future__ import annotations

import json
import logging
import urllib.request
from html import escape

from django.conf import settings

from .models import Lead

logger = logging.getLogger(__name__)


def format_lead(lead: Lead) -> str:
    rows = [
        f"<b>🆕 Yangi ariza: {escape(lead.get_type_display())}</b>",
        f"👤 {escape(lead.name)}",
        f"📞 {escape(lead.phone)}",
    ]
    if lead.email:
        rows.append(f"✉️ {escape(lead.email)}")
    if lead.company:
        rows.append(f"🏢 {escape(lead.company)}")
    if lead.product:
        rows.append(f"🧱 Mahsulot: {escape(lead.product.name_uz)}")
    if lead.finish:
        rows.append(f"🎨 Rang: {escape(lead.finish.name_uz)}")
    if lead.area_m2:
        rows.append(f"📐 Maydon: {lead.area_m2} m²")
    if lead.message:
        rows.append(f"💬 {escape(lead.message[:1000])}")
    return "\n".join(rows)


def notify_new_lead(lead: Lead) -> None:
    token, chat_id = settings.TELEGRAM_BOT_TOKEN, settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        return
    payload = json.dumps(
        {"chat_id": chat_id, "text": format_lead(lead), "parse_mode": "HTML"}
    ).encode()
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=5):
            pass
    except Exception:
        logger.exception("Telegram notification failed for lead %s", lead.pk)
