"""Fill the database with the content alstar-web currently hard-codes.

Sources: ``seed/content.json`` (the uz / ru / en dictionaries exported from
``alstar-web/src/i18n``), ``seed/catalog.json`` and ``seed/projects.json`` (the
colour catalogue and projects, from ``seed/sync_from_web.mjs``) and ``seed/images``
(the largest WebP of every image). Rows left from the 13 Nov sample seed
(``seed/legacy.json``) are switched off, never deleted.

Safe to run repeatedly: existing rows (matched by slug) are left untouched, so
edits made in the admin survive. ``--update`` overwrites texts from the
fixtures; images are only attached where a row has none.
"""

from __future__ import annotations

import json
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Finish, FinishVariant, Product, TechnicalSection
from apps.core.models import Faq, SiteSettings
from apps.news.models import News
from apps.projects.models import Project, ProjectImage, ProjectShot

SEED_DIR = Path(settings.BASE_DIR) / "seed"
LANGS = ("uz", "ru", "en")

PRODUCT_ACCENT = {"pe": "", "b1": "yellow", "a2": "red"}
NEWS_SLUGS = {
    "acp": "what-is-aluminium-composite-panel",
    "fire": "pe-vs-b1-vs-a2",
    "manufacturing": "how-acp-is-manufactured",
    "finish": "surface-finish-and-architecture",
}
# Articles reuse the FAQ answer that covers the same topic as their body.
NEWS_BODY_FROM_FAQ = {"acp": 0, "fire": 1}


class Command(BaseCommand):
    help = "ALSTAR boshlang'ich kontenti va admin foydalanuvchini yaratadi (idempotent)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--update",
            action="store_true",
            help="Mavjud yozuvlar matnini ham fixture'dan qayta yozish",
        )
        parser.add_argument(
            "--no-admin",
            action="store_true",
            help="Superuser yaratmaslik",
        )

    def handle(self, *args, **options):
        self.update = options["update"]
        content = json.loads((SEED_DIR / "content.json").read_text(encoding="utf-8"))
        self.dicts = {lang: content[lang] for lang in LANGS}
        self.stats: dict[str, int] = {}

        with transaction.atomic():
            self.seed_site_settings()
            self.seed_products()
            self.retire_legacy()
            self.seed_finishes()
            self.seed_projects()
            self.seed_news()
            self.seed_technical()
            self.seed_faq()

        if not options["no_admin"]:
            self.seed_admin()

        summary = ", ".join(f"{k}: +{v}" for k, v in self.stats.items())
        self.stdout.write(self.style.SUCCESS(f"Seed tayyor ({summary or "o'zgarish yo'q"})."))

    # ------------------------------------------------------------------ utils

    def per_lang(self, getter, field: str) -> dict[str, str]:
        """``{"name_uz": ..., "name_ru": ..., "name_en": ...}`` from each dictionary."""
        return {f"{field}_{lang}": getter(self.dicts[lang]) or "" for lang in LANGS}

    @staticmethod
    def names(values: dict[str, str], field: str) -> dict[str, str]:
        """``{"uz": .., "ru": ..}`` from a fixture → ``{"name_uz": .., "name_ru": ..}``."""
        return {f"{field}_{lang}": values.get(lang, "") for lang in LANGS}

    def count(self, model) -> None:
        label = str(model._meta.verbose_name_plural)
        self.stats[label] = self.stats.get(label, 0) + 1

    def upsert(
        self,
        model,
        slug: str,
        defaults: dict,
        image_field: str = "image",
        image_name: str | None = None,
    ):
        obj = model.objects.filter(slug=slug).first()
        created = obj is None
        if created:
            obj = model(slug=slug, **defaults)
        elif self.update:
            for key, value in defaults.items():
                setattr(obj, key, value)
        needs_save = created or self.update
        if image_name and not getattr(obj, image_field):
            needs_save |= self.attach(obj, image_field, image_name)
        if needs_save:
            obj.save()
        if created:
            self.count(model)
        return obj

    def attach(self, obj, field: str, image_name: str) -> bool:
        path = SEED_DIR / "images" / f"{image_name}.webp"
        if not path.exists():
            self.stderr.write(f"Rasm topilmadi: {path.name}")
            return False
        with path.open("rb") as fh:
            getattr(obj, field).save(path.name, File(fh), save=False)
        return True

    # ---------------------------------------------------------------- content

    def seed_site_settings(self) -> None:
        if SiteSettings.objects.exists():
            return
        # Values from alstar-web/src/config/site.ts; unconfirmed figures stay null.
        SiteSettings.objects.create(
            company_name="ALSTAR",
            legal_name="ALSTAR",
            tagline="Aluminium Composite Panel",
            email="info@alstar.uz",
            phone_primary="+998 77 000 87 00",
            phone_secondary="+998 77 000 89 00",
            founding_year=2013,
            country="UZ",
            geo_region="UZ",
            stats_years=13,
            stats_facility_m2=None,
            stats_projects=None,
            stats_team=100,
        )
        self.stats["Sayt sozlamalari"] = 1

    def seed_products(self) -> None:
        for i, item in enumerate(self.dicts["en"]["products"]["items"]):
            pid = item["id"]

            def find(d, pid=pid):
                return next(p for p in d["products"]["items"] if p["id"] == pid)

            defaults = {
                "order": i,
                "accent": PRODUCT_ACCENT.get(pid, ""),
                **self.per_lang(lambda d, f=find: f(d)["name"], "name"),
                **self.per_lang(lambda d, f=find: f(d)["type"], "type"),
                **self.per_lang(lambda d, f=find: f(d)["desc"], "description"),
                **self.per_lang(lambda d, f=find: f(d)["spec"], "spec"),
                **self.per_lang(lambda d, f=find: f(d)["imageAlt"], "image_alt"),
            }
            self.upsert(Product, pid, defaults, image_name=f"product-{pid}")

    def seed_finishes(self) -> None:
        """Katalog bo'limlari va ranglar: ``seed/catalog.json`` (alstar-web'dagi katalog)."""
        data = json.loads((SEED_DIR / "catalog.json").read_text(encoding="utf-8"))
        old_names = self.old_card_names()
        for i, group in enumerate(data["finishes"]):
            defaults = {"order": i, "is_active": True, **self.names(group["name"], "name")}
            finish = self.upsert(Finish, group["slug"], defaults, image_name=group["image"])
            # matte/glossy/metallic/wood/marble existed as home-page cards before the
            # catalogue groups: rename and reorder them unless an admin changed the name.
            if not self.update and old_names.get(finish.slug) == finish.name_uz:
                for key, value in defaults.items():
                    setattr(finish, key, value)
                finish.save()
            for j, item in enumerate(group["variants"]):
                defaults = {
                    "finish": finish,
                    "code": item["code"],
                    "ral": item["ral"],
                    "kind": item["kind"],
                    "is_featured": item["featured"],
                    "order": j,
                    "is_active": True,
                    **self.names(item["name"], "name"),
                }
                self.upsert(FinishVariant, item["slug"], defaults, image_name=item["image"])

    def old_card_names(self) -> dict[str, str]:
        """Home-page finish card names (uz) the 13 Nov seed gave the ``Finish`` rows."""
        return {c["id"]: c["name"] for c in self.dicts["uz"]["colours"]["items"]}

    def seed_projects(self) -> None:
        """Loyihalar, galereya va foto devor: ``seed/projects.json`` (alstar-web'dagi loyihalar)."""
        data = json.loads((SEED_DIR / "projects.json").read_text(encoding="utf-8"))
        by_slug = {}
        for i, item in enumerate(data["projects"]):
            defaults = {
                "order": i,
                "is_featured": i == 0,
                "is_concept": False,
                "is_active": True,
                **self.names(item["title"], "title"),
                **self.names(item["finish"], "finish"),
            }
            project = self.upsert(Project, item["slug"], defaults, image_name=item["image"])
            by_slug[project.slug] = project
            # Gallery rows have no natural key: only fill an empty gallery.
            if not project.images.exists():
                for n, name in enumerate(item["gallery"], start=1):
                    image = ProjectImage(project=project, order=n)
                    if self.attach(image, "image", name):
                        image.save()
                        self.count(ProjectImage)

        if ProjectShot.objects.exists():
            return
        for i, shot in enumerate(data["shots"]):
            row = ProjectShot(project=by_slug[shot["project"]], is_wide=shot["wide"], order=i)
            if self.attach(row, "image", shot["image"]):
                row.save()
                self.count(ProjectShot)

    def retire_legacy(self) -> None:
        """13-noyabr seed'idagi namunaviy yozuvlarni nofaol qilish (o'chirmasdan)."""
        legacy = json.loads((SEED_DIR / "legacy.json").read_text(encoding="utf-8"))
        targets = ((Finish, "finishes"), (FinishVariant, "variants"), (Project, "projects"))
        for model, key in targets:
            n = model.objects.filter(slug__in=legacy[key], is_active=True).update(is_active=False)
            if n:
                self.stdout.write(f"Nofaol qilindi — {model._meta.verbose_name_plural}: {n}")

    def seed_news(self) -> None:
        now = timezone.now()
        entries = [("acp", lambda d: d["news"]["feature"])] + [
            (
                item["id"],
                lambda d, nid=item["id"]: next(a for a in d["news"]["items"] if a["id"] == nid),
            )
            for item in self.dicts["en"]["news"]["items"]
        ]
        for i, (nid, find) in enumerate(entries):
            defaults = {
                "is_featured": nid == "acp",
                "published_at": now - timedelta(days=i * 7),
                **self.per_lang(lambda d, f=find: f(d)["cat"], "category"),
                **self.per_lang(lambda d, f=find: f(d)["title"], "title"),
                **self.per_lang(lambda d, f=find: f(d)["alt"], "image_alt"),
            }
            if nid in NEWS_BODY_FROM_FAQ:
                idx = NEWS_BODY_FROM_FAQ[nid]
                defaults.update(
                    self.per_lang(lambda d, idx=idx: d["faq"]["items"][idx]["a"], "excerpt")
                )
                defaults.update(
                    self.per_lang(lambda d, idx=idx: d["faq"]["items"][idx]["a"], "body")
                )
            self.upsert(News, NEWS_SLUGS[nid], defaults, image_name=f"news-{nid}")

    def seed_technical(self) -> None:
        for i, item in enumerate(self.dicts["en"]["technical"]["items"]):
            tid = item["id"]
            defaults = {
                "order": i,
                **self.per_lang(
                    lambda d, tid=tid: next(
                        t["title"] for t in d["technical"]["items"] if t["id"] == tid
                    ),
                    "title",
                ),
            }
            self.upsert(
                TechnicalSection, tid, defaults, image_field="icon", image_name=f"tech-{tid}"
            )

    def seed_faq(self) -> None:
        # FAQ has no natural key; only fill an empty table so admin edits are never duplicated.
        if Faq.objects.exists() and not self.update:
            return
        if self.update:
            Faq.objects.all().delete()
        for i, _ in enumerate(self.dicts["uz"]["faq"]["items"]):
            Faq.objects.create(
                order=i,
                **self.per_lang(lambda d, i=i: d["faq"]["items"][i]["q"], "question"),
                **self.per_lang(lambda d, i=i: d["faq"]["items"][i]["a"], "answer"),
            )
        self.stats["FAQ"] = len(self.dicts["uz"]["faq"]["items"])

    # ------------------------------------------------------------------ admin

    def seed_admin(self) -> None:
        from environ import Env

        env = Env()
        username = env.str("ADMIN_USERNAME", default="")
        password = env.str("ADMIN_PASSWORD", default="")
        if not username or not password:
            self.stdout.write("ADMIN_USERNAME / ADMIN_PASSWORD berilmagan — superuser yaratilmadi.")
            return
        User = get_user_model()
        if User.objects.filter(username=username).exists():
            return
        User.objects.create_superuser(
            username=username,
            password=password,
            email=env.str("ADMIN_EMAIL", default=""),
        )
        self.stdout.write(self.style.SUCCESS(f"Superuser yaratildi: {username}"))
