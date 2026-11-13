"""Branded admin site and the data behind its dashboard.

Themed with django-unfold; sidebar, colours and callbacks live in ``UNFOLD``
(see :mod:`config.settings`).
"""

from __future__ import annotations

from typing import Any

from django.contrib.admin.apps import AdminConfig
from django.http import HttpRequest
from django.urls import reverse
from unfold.sites import UnfoldAdminSite

#: Unfold label variants per lead status.
LEAD_STATUS_VARIANTS = {
    "new": "danger",
    "in_progress": "warning",
    "done": "success",
    "rejected": "",
}


class AlstarAdminSite(UnfoldAdminSite):
    site_header = "ALSTAR"
    site_title = "ALSTAR admin"
    index_title = "Boshqaruv paneli"
    # A distinct name so the template can extend Unfold's `admin/index.html`
    # without extending itself.
    index_template = "admin/dashboard.html"


class AlstarAdminConfig(AdminConfig):
    default_site = "config.admin.AlstarAdminSite"


def environment_callback(request: HttpRequest) -> list[str]:
    """Small label next to the user menu, so staging is never mistaken for prod."""
    from django.conf import settings

    env = settings.APP_ENV
    variant = {"production": "danger", "staging": "warning"}.get(env, "info")
    return [env, variant]


def dashboard_callback(request: HttpRequest, context: dict[str, Any]) -> dict[str, Any]:
    from apps.catalog.models import Finish, FinishVariant, Product, TechnicalDocument
    from apps.leads.models import Lead
    from apps.news.models import News
    from apps.projects.models import Project

    leads_url = reverse("admin:leads_lead_changelist")
    new_leads = Lead.objects.filter(status=Lead.Status.NEW).count()

    context.update(
        {
            "kpis": [
                {
                    "title": "Yangi arizalar",
                    "value": new_leads,
                    "footer": f"Jami: {Lead.objects.count()}",
                    "icon": "inbox",
                    "url": f"{leads_url}?status__exact=new",
                },
                {
                    "title": "Mahsulotlar",
                    "value": Product.objects.active().count(),
                    "footer": (
                        f"Teksturalar: {Finish.objects.active().count()} · "
                        f"Ranglar: {FinishVariant.objects.active().count()}"
                    ),
                    "icon": "view_in_ar",
                    "url": reverse("admin:catalog_product_changelist"),
                },
                {
                    "title": "Loyihalar",
                    "value": Project.objects.active().count(),
                    "footer": "Saytda ko'rinadigan",
                    "icon": "apartment",
                    "url": reverse("admin:projects_project_changelist"),
                },
                {
                    "title": "Maqolalar",
                    "value": News.objects.published().count(),
                    "footer": f"Texnik hujjatlar: {TechnicalDocument.objects.active().count()}",
                    "icon": "newspaper",
                    "url": reverse("admin:news_news_changelist"),
                },
            ],
            "new_leads": new_leads,
            "leads_url": leads_url,
            "recent_leads": [
                {
                    "lead": lead,
                    "url": reverse("admin:leads_lead_change", args=[lead.pk]),
                    "variant": LEAD_STATUS_VARIANTS.get(lead.status, ""),
                }
                for lead in Lead.objects.select_related("product")[:8]
            ],
            "quick_links": [
                {"title": "Yangi maqola", "icon": "add", "url": reverse("admin:news_news_add")},
                {
                    "title": "Yangi loyiha",
                    "icon": "add",
                    "url": reverse("admin:projects_project_add"),
                },
                {
                    "title": "Hujjat yuklash",
                    "icon": "upload_file",
                    "url": reverse("admin:catalog_technicaldocument_add"),
                },
                {
                    "title": "Sayt sozlamalari",
                    "icon": "settings",
                    "url": reverse("admin:core_sitesettings_changelist"),
                },
                {"title": "API hujjatlari", "icon": "api", "url": "/api/docs/"},
            ],
        }
    )
    return context
