from unittest import mock

import pytest

from apps.leads.models import Lead
from apps.leads.notifications import format_lead

pytestmark = pytest.mark.django_db


def payload(**overrides):
    data = {
        "type": "quote",
        "name": "Aziz Karimov",
        "phone": "+998 90 123 45 67",
        "email": "aziz@example.com",
        "company": "Build LLC",
        "product": "a2",
        "finish": "matte",
        "area_m2": "1250.5",
        "message": "Fasad uchun narx kerak",
        "language": "uz",
    }
    data.update(overrides)
    return data


def test_create_lead(api, seeded):
    res = api.post(
        "/api/leads/", payload(), format="json", REMOTE_ADDR="10.0.0.7", HTTP_USER_AGENT="pytest"
    )
    assert res.status_code == 201, res.json()
    lead = Lead.objects.get()
    assert lead.status == Lead.Status.NEW
    assert lead.product.slug == "a2" and lead.finish.slug == "matte"
    assert str(lead.area_m2) == "1250.50"
    assert lead.ip_address == "10.0.0.7" and lead.user_agent == "pytest"
    assert "ip_address" not in res.json() and "status" not in res.json()


def test_minimal_lead(api, db):
    res = api.post("/api/leads/", {"name": "Ali", "phone": "998901234567"}, format="json")
    assert res.status_code == 201
    assert Lead.objects.get().type == Lead.Type.GENERAL


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("phone", "abc"),
        ("phone", "12"),
        ("name", " "),
        ("type", "spam"),
        ("product", "unknown"),
        ("area_m2", "-5"),
        ("email", "not-an-email"),
    ],
)
def test_invalid_lead(api, seeded, field, value):
    res = api.post("/api/leads/", payload(**{field: value}), format="json")
    assert res.status_code == 400
    assert field in res.json()
    assert not Lead.objects.exists()


def test_missing_required_fields(api, db):
    res = api.post("/api/leads/", {}, format="json")
    assert res.status_code == 400
    assert {"name", "phone"} <= set(res.json())


def test_honeypot_blocks_bots(api, seeded):
    res = api.post("/api/leads/", payload(website="http://spam"), format="json")
    assert res.status_code == 400
    assert not Lead.objects.exists()


def test_client_cannot_set_status(api, seeded):
    api.post("/api/leads/", payload(status="done"), format="json")
    assert Lead.objects.get().status == Lead.Status.NEW


def test_lead_throttle(api, db, settings):
    settings.REST_FRAMEWORK = {
        **settings.REST_FRAMEWORK,
        "DEFAULT_THROTTLE_RATES": {"leads": "2/hour"},
    }
    from rest_framework.throttling import ScopedRateThrottle

    with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"leads": "2/hour"}):
        codes = [
            api.post(
                "/api/leads/", {"name": "Ali", "phone": "+998901234567"}, format="json"
            ).status_code
            for _ in range(3)
        ]
    assert codes == [201, 201, 429]


def test_spoofed_forwarded_for_cannot_bypass_throttle(api, db):
    from rest_framework.throttling import ScopedRateThrottle

    with mock.patch.object(ScopedRateThrottle, "THROTTLE_RATES", {"leads": "2/hour"}):
        codes = [
            api.post(
                "/api/leads/",
                {"name": "Ali", "phone": "+998901234567"},
                format="json",
                REMOTE_ADDR="10.0.0.9",
                HTTP_X_FORWARDED_FOR=f"1.2.3.{i}",
            ).status_code
            for i in range(3)
        ]
    assert codes == [201, 201, 429]
    # The stored IP is the real peer, not the client-supplied header.
    assert set(Lead.objects.values_list("ip_address", flat=True)) == {"10.0.0.9"}


def test_lead_form_ignores_admin_session(seeded, superuser):
    from rest_framework.test import APIClient

    client = APIClient(enforce_csrf_checks=True)
    client.force_login(superuser)
    res = client.post("/api/leads/", payload(), format="json")
    assert res.status_code == 201


def test_telegram_notification_sent_on_commit(
    api, seeded, settings, django_capture_on_commit_callbacks
):
    settings.TELEGRAM_BOT_TOKEN = "token"
    settings.TELEGRAM_CHAT_ID = "42"
    with (
        mock.patch("apps.leads.notifications.urllib.request.urlopen") as urlopen,
        django_capture_on_commit_callbacks(execute=True),
    ):
        api.post("/api/leads/", payload(), format="json")
    assert urlopen.call_count == 1
    request = urlopen.call_args.args[0]
    assert "bottoken/sendMessage" in request.full_url


def test_telegram_disabled_without_token(api, seeded, settings, django_capture_on_commit_callbacks):
    settings.TELEGRAM_BOT_TOKEN = ""
    with (
        mock.patch("apps.leads.notifications.urllib.request.urlopen") as urlopen,
        django_capture_on_commit_callbacks(execute=True),
    ):
        api.post("/api/leads/", payload(), format="json")
    urlopen.assert_not_called()


def test_format_lead_escapes_html(seeded):
    lead = Lead.objects.create(name="<b>X</b>", phone="+998901234567", message="a & b")
    text = format_lead(lead)
    assert "&lt;b&gt;X&lt;/b&gt;" in text and "a &amp; b" in text
