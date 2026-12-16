import hashlib
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse
from PIL import Image

from apps.catalog.models import Certificate, Finish, FinishVariant, Product, TechnicalSection
from apps.core.models import Faq, SiteSettings
from apps.leads.models import Lead
from apps.news.models import News
from apps.projects.models import Project, ProjectImage, ProjectShot

pytestmark = pytest.mark.django_db

ADMIN_MODELS = [
    ("catalog", "product"),
    ("catalog", "finish"),
    ("catalog", "finishvariant"),
    ("catalog", "technicalsection"),
    ("catalog", "technicaldocument"),
    ("catalog", "certificate"),
    ("projects", "project"),
    ("projects", "projectshot"),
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
            ProjectImage,
            ProjectShot,
            News,
            TechnicalSection,
            Certificate,
            Faq,
            SiteSettings,
        )
    }


def test_seed_is_idempotent(seeded):
    first = counts()
    assert first == {
        "Product": 3,
        "Finish": 6,
        "FinishVariant": 48,
        "Project": 7,
        "ProjectImage": 14,
        "ProjectShot": 21,
        "News": 8,
        "TechnicalSection": 5,
        "Certificate": 10,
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
    assert all(p.image for p in Project.objects.all())
    assert all(p.images.count() == 2 for p in Project.objects.all())
    assert all(s.image.name.endswith(".webp") for s in ProjectShot.objects.all())


def test_seed_turns_old_finish_cards_into_catalogue_groups(db, client):
    """A database seeded on 13 Nov: the plain seed (no --update) renames and reorders."""
    Finish.objects.create(slug="matte", name_uz="Mat ranglar", order=0)
    Finish.objects.create(slug="mirror", name_uz="Ko‘zgu effektli ranglar", order=2)
    Finish.objects.create(slug="metallic", name_uz="Metallik ranglar", order=3)
    Finish.objects.create(slug="wood", name_uz="Yog‘och naqshlari", order=4)
    Finish.objects.create(slug="marble", name_uz="Tahrirlangan nom", order=5)
    call_command("seed_alstar", "--no-admin", verbosity=0)
    data = client.get("/api/finishes/?lang=uz").json()
    assert [f["slug"] for f in data] == ["matte", "glossy", "metallic", "special", "wood", "marble"]
    names = {f["slug"]: f["name"] for f in data}
    assert names["wood"] == "Yog‘och teksturasi"
    assert names["marble"] == "Tahrirlangan nom"  # an admin edit is kept
    assert client.get("/api/finishes/wood/?lang=ru").json()["name"] == "Текстура дерева"


OLD_SPEC = "Yong‘inga chidamli o‘zak · B1"


def test_seed_refreshes_untouched_old_content(db):
    """A database from the 14 Dec deploy: the plain seed brings old values up to date."""
    SiteSettings.objects.create()
    Product.objects.create(slug="b1", name_uz="ALSTAR B1", spec_uz=OLD_SPEC)
    old = News.objects.create(slug="pe-vs-b1-vs-a2", title_uz="Eski", is_featured=True)
    call_command("seed_alstar", "--no-admin", verbosity=0)
    assert "EN 13501-1 B-s1" in Product.objects.get(slug="b1").spec_uz
    assert SiteSettings.objects.get().instagram == "https://www.instagram.com/alstar.uz"
    old.refresh_from_db()
    assert old.is_active is False
    # Re-activated by an admin: later deploys leave it alone.
    News.objects.filter(pk=old.pk).update(is_active=True)
    call_command("seed_alstar", "--no-admin", verbosity=0)
    old.refresh_from_db()
    assert old.is_active is True


def test_seed_converts_untouched_p_block_articles(seeded):
    from apps.core.management.commands.seed_alstar import Command

    first, second = News.objects.order_by("-published_at")[:2]
    good = first.body_uz
    assert "<p>" not in good and "<br><br>" in good
    News.objects.filter(pk=first.pk).update(body_uz=Command.as_p_blocks(good))
    News.objects.filter(pk=second.pk).update(body_uz="<p>Tahrirlangan</p>")
    call_command("seed_alstar", "--no-admin", verbosity=0)
    first.refresh_from_db()
    second.refresh_from_db()
    assert first.body_uz == good
    assert second.body_uz == "<p>Tahrirlangan</p>"


def test_seed_keeps_edited_contacts_and_specs(db):
    SiteSettings.objects.create(telegram="https://t.me/boshqa")
    Product.objects.create(slug="b1", name_uz="ALSTAR B1", spec_uz="O‘z yorlig‘im")
    call_command("seed_alstar", "--no-admin", verbosity=0)
    row = SiteSettings.objects.get()
    assert (row.telegram, row.address_uz) == ("https://t.me/boshqa", "")
    assert Product.objects.get(slug="b1").spec_uz == "O‘z yorlig‘im"


def test_seed_replaces_old_seed_image_but_not_an_upload(seeded, monkeypatch):
    from apps.core.management.commands import seed_alstar

    colour = FinishVariant.objects.get(slug="metallic-als-003")
    other = FinishVariant.objects.get(slug="metallic-als-008")
    before = {v.slug: v.image.name for v in (colour, other)}
    with colour.image.open("rb") as fh:
        md5 = hashlib.md5(fh.read()).hexdigest()
    load = seed_alstar.Command.load

    def patched(name):
        data = load(name)
        if name == "legacy.json":
            data["images"] = {
                "colour-metallic-als-003": md5,  # still the seed's file
                "colour-metallic-als-008": "0" * 32,  # something else was uploaded
            }
        return data

    monkeypatch.setattr(seed_alstar.Command, "load", staticmethod(patched))
    call_command("seed_alstar", "--no-admin", verbosity=0)
    colour.refresh_from_db()
    other.refresh_from_db()
    assert colour.image.name != before[colour.slug]
    assert other.image.name == before[other.slug]


@pytest.mark.parametrize("model", [Product, News])
def test_uploaded_photos_become_webp(db, model):
    buf = BytesIO()
    Image.new("RGB", (2800, 1400), "red").save(buf, "PNG")
    title = "name_uz" if model is Product else "title_uz"
    obj = model.objects.create(
        slug="yangi", image=SimpleUploadedFile("a.png", buf.getvalue()), **{title: "Yangi"}
    )
    assert obj.image.name.endswith(".webp") and obj.image.width == 1400


def test_seed_retires_legacy_samples(seeded):
    """Rows of the 13 Nov sample seed are switched off, never deleted."""
    old = Project.objects.create(slug="commercial", title_uz="Tijorat binosi fasadi")
    Finish.objects.create(slug="exclusive", name_uz="Eksklyuziv ranglar")
    call_command("seed_alstar", "--no-admin", verbosity=0)
    old.refresh_from_db()
    assert old.is_active is False
    assert Finish.objects.get(slug="exclusive").is_active is False
    assert Project.objects.filter(is_active=True).count() == 7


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
        (Project, {"slug": "bodomzor"}),
        (ProjectShot, {"order": 0}),
        (News, {"slug": "pe-b1-a2-farqi"}),
        (TechnicalSection, {"slug": "fire"}),
        (Certificate, {"slug": "fire-b1"}),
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
