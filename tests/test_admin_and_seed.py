import pytest
from django.core.management import call_command
from django.urls import reverse

from apps.catalog.models import Finish, FinishVariant, Product, TechnicalSection
from apps.core.models import Faq, SiteSettings
from apps.leads.models import Lead
from apps.news.models import News
from apps.projects.models import Project

pytestmark = pytest.mark.django_db

ADMIN_MODELS = [
    ("catalog", "product"),
    ("catalog", "finish"),
    ("catalog", "finishvariant"),
    ("catalog", "technicalsection"),
    ("catalog", "technicaldocument"),
    ("projects", "project"),
    ("news", "news"),
    ("core", "faq"),
    ("leads", "lead"),
    ("accounts", "user"),
]


def counts():
    return {
        m.__name__: m.objects.count()
        for m in (
            Product,
            Finish,
            FinishVariant,
            Project,
            News,
            TechnicalSection,
            Faq,
            SiteSettings,
        )
    }


def test_seed_is_idempotent(seeded):
    first = counts()
    assert first == {
        "Product": 3,
        "Finish": 8,
        "FinishVariant": 41,
        "Project": 4,
        "News": 4,
        "TechnicalSection": 5,
        "Faq": 6,
        "SiteSettings": 1,
    }
    call_command("seed_alstar", "--no-admin", verbosity=0)
    assert counts() == first


def test_seed_keeps_admin_edits(seeded):
    Product.objects.filter(slug="pe").update(name_uz="Tahrirlangan")
    call_command("seed_alstar", "--no-admin", verbosity=0)
    assert Product.objects.get(slug="pe").name_uz == "Tahrirlangan"
    call_command("seed_alstar", "--no-admin", "--update", verbosity=0)
    assert Product.objects.get(slug="pe").name_uz == "ALSTAR PE"
    assert Faq.objects.count() == 6


def test_seed_attaches_images(seeded):
    assert all(p.image for p in Product.objects.all())
    assert all(s.icon for s in TechnicalSection.objects.all())
    assert all(v.image.name.endswith(".webp") for v in FinishVariant.objects.all())


def test_seed_creates_admin_from_env(db, monkeypatch, django_user_model):
    monkeypatch.setenv("ADMIN_USERNAME", "boss")
    monkeypatch.setenv("ADMIN_PASSWORD", "Very-secret-1")
    call_command("seed_alstar", verbosity=0)
    user = django_user_model.objects.get(username="boss")
    assert user.is_superuser and user.check_password("Very-secret-1")


@pytest.mark.parametrize(("app", "model"), ADMIN_MODELS)
def test_admin_changelist_and_add(client, superuser, seeded, app, model):
    client.force_login(superuser)
    assert client.get(reverse(f"admin:{app}_{model}_changelist")).status_code == 200
    add = client.get(reverse(f"admin:{app}_{model}_add"))
    # Leads come only from the site form, so adding by hand is disabled.
    assert add.status_code == (403 if model == "lead" else 200)


@pytest.mark.parametrize(
    ("model", "lookup"),
    [
        (Product, {"slug": "a2"}),
        (Finish, {"slug": "wood"}),
        (FinishVariant, {"code": "ALS-029"}),
        (Project, {"slug": "office"}),
        (News, {"slug": "pe-vs-b1-vs-a2"}),
        (TechnicalSection, {"slug": "fire"}),
    ],
)
def test_admin_change_pages(client, superuser, seeded, model, lookup):
    client.force_login(superuser)
    obj = model.objects.get(**lookup)
    url = reverse(f"admin:{model._meta.app_label}_{model._meta.model_name}_change", args=[obj.pk])
    assert client.get(url).status_code == 200


def test_dashboard(client, superuser, seeded):
    Lead.objects.create(name="Ali", phone="+998901234567")
    client.force_login(superuser)
    res = client.get("/admin/")
    assert res.status_code == 200
    html = res.content.decode()
    assert "Yangi arizalar" in html and "1 ta yangi ariza" in html


def test_site_settings_is_singleton(client, superuser, seeded):
    client.force_login(superuser)
    res = client.get(reverse("admin:core_sitesettings_changelist"))
    obj = SiteSettings.objects.get()
    assert res.status_code == 302
    assert res.url == reverse("admin:core_sitesettings_change", args=[obj.pk])
    assert client.get(reverse("admin:core_sitesettings_add")).status_code == 403
    assert client.get(reverse("admin:core_sitesettings_change", args=[obj.pk])).status_code == 200


def test_lead_admin_status_change(client, superuser, db):
    lead = Lead.objects.create(name="Ali", phone="+998901234567")
    client.force_login(superuser)
    url = reverse("admin:leads_lead_change", args=[lead.pk])
    assert client.get(url).status_code == 200
    res = client.post(url, {"status": "in_progress", "manager_note": "Qo'ng'iroq qilindi"})
    assert res.status_code == 302
    lead.refresh_from_db()
    assert lead.status == "in_progress" and lead.manager_note == "Qo'ng'iroq qilindi"
    assert lead.name == "Ali"


def test_lead_admin_bulk_action(client, superuser, db):
    leads = [Lead.objects.create(name=f"L{i}", phone="+998901234567") for i in range(2)]
    client.force_login(superuser)
    res = client.post(
        reverse("admin:leads_lead_changelist"),
        {
            "action": "mark_done",
            "_selected_action": [str(lead.pk) for lead in leads],
        },
    )
    assert res.status_code == 302
    assert set(Lead.objects.values_list("status", flat=True)) == {"done"}


def test_anonymous_redirected_from_admin(client, db):
    res = client.get("/admin/")
    assert res.status_code == 302 and "/admin/login/" in res.url


def test_admin_upload_is_converted_to_webp(seeded):
    from io import BytesIO

    from django.core.files.uploadedfile import SimpleUploadedFile
    from PIL import Image

    buf = BytesIO()
    Image.new("RGB", (2400, 1300), (40, 40, 40)).save(buf, "PNG")
    variant = FinishVariant(
        finish=Finish.objects.get(slug="matte"),
        code="ALS-099",
        name_uz="Sinov",
        image=SimpleUploadedFile("swatch.png", buf.getvalue(), content_type="image/png"),
    )
    variant.save()
    assert variant.slug == "als-099-sinov"
    assert variant.image.name.endswith(".webp")
    with Image.open(variant.image.path) as img:
        assert img.format == "WEBP" and img.width == 1400
