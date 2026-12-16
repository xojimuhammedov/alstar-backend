import hashlib
from datetime import timedelta

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone

from apps.catalog.models import Certificate, Product, TechnicalDocument, TechnicalSection
from apps.news.models import News
from apps.projects.models import Project

pytestmark = pytest.mark.django_db


def test_health(api):
    res = api.get("/api/health/")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_products_list_returns_all_languages(api, seeded):
    res = api.get("/api/products/")
    assert res.status_code == 200
    data = res.json()
    assert [p["slug"] for p in data] == ["pe", "b1", "a2"]
    assert data[2]["name_uz"] == "ALSTAR A2"
    assert data[2]["name_en"] == "A2 / FR-A2"
    assert data[2]["accent"] == "red"
    assert data[0]["image"].startswith("http://testserver/media/products/")


def test_lang_param_flattens_translations(api, seeded):
    res = api.get("/api/products/?lang=ru")
    item = res.json()[1]
    assert item["name"] == "B1 / FR-B1"
    assert "name_ru" not in item and "name_uz" not in item


def test_lang_falls_back_to_uzbek(api, seeded):
    Product.objects.filter(slug="pe").update(name_en="")
    res = api.get("/api/products/pe/?lang=en")
    assert res.json()["name"] == "ALSTAR PE"


def test_unknown_lang_is_ignored(api, seeded):
    item = api.get("/api/products/?lang=de").json()[0]
    assert "name_uz" in item


def test_product_detail_by_slug(api, seeded):
    res = api.get("/api/products/a2/")
    assert res.status_code == 200
    assert res.json()["slug"] == "a2"
    assert res.json()["documents"] == []
    assert api.get("/api/products/nope/").status_code == 404


def test_inactive_product_is_hidden(api, seeded):
    Product.objects.filter(slug="pe").update(is_active=False)
    assert [p["slug"] for p in api.get("/api/products/").json()] == ["b1", "a2"]
    assert api.get("/api/products/pe/").status_code == 404


def test_finishes(api, seeded):
    data = api.get("/api/finishes/?lang=uz").json()
    # The six groups of the printed catalogue, in its page order.
    assert [f["slug"] for f in data] == ["matte", "glossy", "metallic", "special", "wood", "marble"]
    assert data[0] == {**data[0], "slug": "matte", "name": "Mat ranglar"}
    assert api.get("/api/finishes/wood/").status_code == 200


def test_finishes_include_variants(api, seeded):
    data = {f["slug"]: f for f in api.get("/api/finishes/?lang=ru").json()}
    matte = data["matte"]
    assert matte["variants_count"] == len(matte["variants"]) == 15
    assert matte["featured"]["code"] == "ALS-028"
    assert matte["featured"]["name"] == "Антрацитово-серый"
    assert matte["variants"][0]["finish"] == "matte"
    assert matte["variants"][0]["code"] == "ALS-012"
    assert matte["variants"][0]["slug"] == "matte-als-012"
    assert matte["variants"][0]["ral"] == "RAL 9003"
    assert matte["variants"][0]["image"].endswith(".webp")
    assert sum(f["variants_count"] for f in data.values()) == 48
    special = data["special"]["variants"]
    assert [(v["code"], v["ral"], v["kind"]) for v in special] == [
        ("ALS-025", "", "Mirror"),
        ("ALS-026", "", "Mirror"),
        ("ALS-044", "", "Sparkling"),
        ("ALS-034", "", "Brush"),
    ]


def test_inactive_variant_is_hidden(api, seeded):
    from apps.catalog.models import FinishVariant

    FinishVariant.objects.filter(code="ALS-028").update(is_active=False)
    matte = api.get("/api/finishes/matte/?lang=uz").json()
    assert matte["variants_count"] == 14
    # Featured falls back to the first remaining colour.
    assert matte["featured"]["code"] == matte["variants"][0]["code"]


def test_finish_variants_filter_and_search(api, seeded):
    assert len(api.get("/api/finish-variants/").json()) == 48
    wood = api.get("/api/finish-variants/?finish=wood&lang=en").json()
    assert len(wood) == 6 and {v["finish"] for v in wood} == {"wood"}
    assert wood[0]["name"] == "Oak 2022"
    both = api.get("/api/finish-variants/?finish=special,wood").json()
    assert len(both) == 10
    # Matte and glossy anthracite share RAL 7016; catalogue order is kept.
    found = api.get("/api/finish-variants/?search=7016").json()
    assert [v["slug"] for v in found] == ["matte-als-028", "glossy-als-050"]
    # The group name matches too, as in the site's static search: all nine marbles.
    assert len(api.get("/api/finish-variants/?search=мрамор").json()) == 9
    assert [v["code"] for v in api.get("/api/finish-variants/?search=штрих").json()] == ["ALS-034"]
    # ALS-050 is printed twice in the catalogue (glossy and marble): distinct slugs.
    slugs = [v["slug"] for v in api.get("/api/finish-variants/?search=ALS-050").json()]
    assert slugs == ["glossy-als-050", "marble-als-050"]


def test_variants_of_inactive_finish_are_hidden(api, seeded):
    from apps.catalog.models import Finish

    Finish.objects.filter(slug="wood").update(is_active=False)
    assert api.get("/api/finish-variants/?finish=wood").json() == []


def test_projects_list_and_detail(api, seeded):
    res = api.get("/api/projects/")
    body = res.json()
    assert body["count"] == 7
    assert [p["slug"] for p in body["results"]] == [
        "nyuport-g1",
        "oqtepa-lavash",
        "kumushkon",
        "ornament",
        "pavilion",
        "bodomzor",
        "turkiston",
    ]
    assert body["results"][0]["is_featured"] is True
    assert body["results"][0]["is_concept"] is False
    featured = api.get("/api/projects/?is_featured=true").json()
    assert featured["count"] == 1
    detail = api.get("/api/projects/bodomzor/?lang=en").json()
    assert detail["title"] == "Office building in Bodomzor"
    assert detail["finish"] == "White and anthracite G1 low-flammability panels"
    assert detail["image"].endswith(".webp")
    assert [i["order"] for i in detail["images"]] == [1, 2]
    assert detail["products"] == []
    uz = api.get("/api/projects/?lang=uz").json()["results"][0]
    assert uz["finish"].startswith("G1")


def test_project_shots(api, seeded):
    shots = api.get("/api/project-shots/?lang=ru").json()
    assert len(shots) == 21
    assert shots[0] == {**shots[0], "project": "nyuport-g1", "is_wide": False}
    assert shots[0]["project_title"] == "Жилой комплекс «Newport»"
    assert [i for i, s in enumerate(shots) if s["is_wide"]] == [4, 9, 14]
    assert len(api.get("/api/project-shots/?project=pavilion").json()) == 5
    Project.objects.filter(slug="pavilion").update(is_active=False)
    assert len(api.get("/api/project-shots/").json()) == 16


def test_news_list_featured_first_and_detail(api, seeded):
    body = api.get("/api/news/?lang=en").json()
    assert body["count"] == 8
    # Same order as the site's articles page.
    assert [n["slug"] for n in body["results"]][:3] == [
        "alyuminiy-kompozit-panel-nima",
        "pe-b1-a2-farqi",
        "b1-granula-ishlab-chiqarish",
    ]
    assert body["results"][0]["is_featured"] is True
    assert body["results"][0]["title"] == "What Is an Aluminium Composite Panel?"
    assert body["results"][0]["published_at"].startswith("2026-11-24")
    detail = api.get("/api/news/pe-b1-a2-farqi/?lang=uz").json()
    assert detail["title"] == "PE, B1 va A2: farqi nimada?"
    # HTML for the admin's editor, no leftovers of the site's markup.
    assert detail["body"].startswith("<div>") and "<h2>" in detail["body"]
    assert "**" not in detail["body"] and "## " not in detail["body"]


def test_unpublished_news_hidden(api, seeded):
    from datetime import timedelta

    from django.utils import timezone

    News.objects.filter(slug="pe-b1-a2-farqi").update(
        published_at=timezone.now() + timedelta(days=3)
    )
    assert api.get("/api/news/").json()["count"] == 7
    assert api.get("/api/news/pe-b1-a2-farqi/").status_code == 404


def test_technical_sections_with_documents(api, seeded):
    section = TechnicalSection.objects.get(slug="certificates")
    TechnicalDocument.objects.create(
        section=section,
        product=Product.objects.get(slug="a2"),
        title_uz="A2 sertifikati",
        file=SimpleUploadedFile("cert.pdf", b"%PDF-1.4 test", content_type="application/pdf"),
    )
    sections = api.get("/api/technical/sections/?lang=uz").json()
    assert [s["slug"] for s in sections] == [
        "datasheets",
        "installation",
        "certificates",
        "fire",
        "downloads",
    ]
    cert = next(s for s in sections if s["slug"] == "certificates")
    assert cert["documents"][0]["title"] == "A2 sertifikati"
    assert cert["documents"][0]["file_size"] == len(b"%PDF-1.4 test")

    docs = api.get("/api/technical/documents/?product=a2").json()
    assert docs["count"] == 1
    assert api.get("/api/technical/documents/?section=fire").json()["count"] == 0
    product = api.get("/api/products/a2/").json()
    assert len(product["documents"]) == 1


def add_documents(n: int):
    for section in TechnicalSection.objects.all():
        for i in range(n):
            TechnicalDocument.objects.create(
                section=section,
                product=Product.objects.get(slug="a2"),
                title_uz=f"ALSTAR katalogi {i}",
                file=SimpleUploadedFile("Каталог (1).PDF", b"%PDF-1.4 test"),
            )


def test_content_lists_documents_in_constant_queries(api, seeded, django_assert_max_num_queries):
    add_documents(3)
    with django_assert_max_num_queries(20):
        data = api.get("/api/content/").json()
    downloads = next(s for s in data["technical"] if s["slug"] == "downloads")
    assert len(downloads["documents"]) == 3
    doc = downloads["documents"][0]
    # Readable name for the visitor's downloads folder, still unique on disk.
    assert doc["file"].endswith("/alstar-katalogi-0.pdf")
    assert doc["file"].startswith("http://testserver/media/technical/files/")
    assert doc["file_size"] == 13


def test_expired_certificates_are_hidden(api, seeded):
    def slugs(url="/api/certificates/"):
        return [c["slug"] for c in api.get(url).json()]

    # The FR B1 report ended on 11.03.2026.
    assert "fire-b1" not in slugs() and "iso-9001" in slugs()
    assert api.get("/api/certificates/fire-b1/").status_code == 404

    today = timezone.localdate()
    iso = Certificate.objects.filter(slug="iso-9001")
    iso.update(valid_until=today)
    assert "iso-9001" in slugs()  # the last day still counts
    iso.update(valid_until=today - timedelta(days=1))
    assert "iso-9001" not in slugs()
    assert "iso-9001" not in [c["slug"] for c in api.get("/api/content/").json()["certificates"]]
    iso.update(valid_until=None)
    assert "iso-9001" in slugs()
    iso.update(is_active=False)
    assert "iso-9001" not in slugs()


def test_certificate_fields(api, seeded):
    cert = api.get("/api/certificates/fire-ng-ru/?lang=en").json()
    assert cert["title"] == "Non-combustibility certificate (NG)"
    assert cert["valid_until"] == "2029-08-29"
    assert cert["is_fire"] is True and cert["kind"] == "certificate"
    assert cert["file"] is None and cert["file_size"] is None


def test_faq(api, seeded):
    data = api.get("/api/faq/?lang=ru").json()
    assert len(data) == 6
    assert data[0]["question"].startswith("Что такое")


def test_site_settings(api, seeded):
    data = api.get("/api/site/").json()
    assert data["email"] == "info@alstar.uz"
    assert data["phones"] == ["+998 77 000 87 00", "+998 77 000 89 00"]
    assert data["stats"] == {"years": 13, "facility_m2": None, "projects": None, "team": 100}
    assert data["geo"] == {"lat": 41.278252, "lng": 69.146433}
    assert data["address_uz"] == "Toshkent sh., Izza ko‘chasi, 59"
    assert len(data["same_as"]) == 4


def test_home_aggregates_everything(api, seeded):
    data = api.get("/api/home/?lang=uz").json()
    assert set(data) == {"site", "products", "finishes", "projects", "news", "technical", "faq"}
    assert len(data["products"]) == 3
    assert len(data["finishes"]) == 6
    assert len(data["news"]) == 4
    assert data["news"][0]["slug"] == "alyuminiy-kompozit-panel-nima"
    assert data["products"][0]["name"] == "ALSTAR PE"


def test_content_for_the_site(api, seeded, django_assert_max_num_queries):
    with django_assert_max_num_queries(20):
        res = api.get("/api/content/", HTTP_ACCEPT_ENCODING="gzip", HTTP_ORIGIN="https://alstar.uz")
    assert res["Content-Encoding"] == "gzip"
    assert res["Cache-Control"] == "public, max-age=60"
    data = api.get("/api/content/").json()
    assert {k: len(v) for k, v in data.items() if k != "site"} == {
        "products": 3,
        "finishes": 6,
        "projects": 7,
        "shots": 21,
        "news": 8,
        "technical": 5,
        "certificates": 9,  # 10 minus the expired FR B1 report
        "faq": 6,
    }
    # Every language at once, full bodies, and the image facts the site compares.
    assert data["news"][0]["title_ru"] and data["news"][0]["body_uz"].startswith("<div>")
    assert data["projects"][0]["images"][0]["image_info"]["width"] == 800
    seed = (settings.BASE_DIR / "seed/images/product-pe.webp").read_bytes()
    assert data["products"][0]["image_info"]["hash"] == hashlib.md5(seed).hexdigest()


def test_schema_and_docs(api):
    assert api.get("/api/schema/").status_code == 200
    assert api.get("/api/docs/").status_code == 200


def test_jwt_login_and_me(api, superuser):
    res = api.post("/api/auth/token/", {"username": "root", "password": "S3cure-pass!"})
    assert res.status_code == 200
    access = res.json()["access"]
    assert api.get("/api/auth/me/").status_code == 401
    api.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
    me = api.get("/api/auth/me/").json()
    assert me["username"] == "root" and me["is_superuser"] is True


def test_jwt_rejects_wrong_password(api, superuser):
    res = api.post("/api/auth/token/", {"username": "root", "password": "wrong"})
    assert res.status_code == 401


def test_content_is_read_only(api, seeded):
    assert api.post("/api/products/", {"slug": "x"}).status_code == 405
    assert api.delete("/api/products/pe/").status_code == 405
