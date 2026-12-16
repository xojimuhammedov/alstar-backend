from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView
from drf_spectacular.utils import extend_schema, extend_schema_view
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.accounts.views import MeView
from apps.catalog.views import (
    CertificateViewSet,
    FinishVariantViewSet,
    FinishViewSet,
    ProductViewSet,
    TechnicalDocumentViewSet,
    TechnicalSectionViewSet,
)
from apps.core.views import ContentView, FaqViewSet, HealthView, HomeView, SiteSettingsView
from apps.leads.views import LeadCreateView
from apps.news.views import NewsViewSet
from apps.projects.views import ProjectShotViewSet, ProjectViewSet

router = DefaultRouter(trailing_slash=True)
router.register("products", ProductViewSet, basename="product")
router.register("finishes", FinishViewSet, basename="finish")
router.register("finish-variants", FinishVariantViewSet, basename="finish-variant")
router.register("projects", ProjectViewSet, basename="project")
router.register("project-shots", ProjectShotViewSet, basename="project-shot")
router.register("news", NewsViewSet, basename="news")
router.register("technical/sections", TechnicalSectionViewSet, basename="technical-section")
router.register("technical/documents", TechnicalDocumentViewSet, basename="technical-document")
router.register("certificates", CertificateViewSet, basename="certificate")
router.register("faq", FaqViewSet, basename="faq")

auth_tag = extend_schema(tags=["Auth"])
TokenView = extend_schema_view(post=auth_tag)(TokenObtainPairView)
RefreshView = extend_schema_view(post=auth_tag)(TokenRefreshView)

api_patterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("content/", ContentView.as_view(), name="content"),
    path("home/", HomeView.as_view(), name="home"),
    path("site/", SiteSettingsView.as_view(), name="site-settings"),
    path("leads/", LeadCreateView.as_view(), name="lead-create"),
    path("auth/token/", TokenView.as_view(), name="token-obtain"),
    path("auth/token/refresh/", RefreshView.as_view(), name="token-refresh"),
    path("auth/me/", MeView.as_view(), name="me"),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("", include(router.urls)),
]

urlpatterns = [
    path("", RedirectView.as_view(url="/admin/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/", include(api_patterns)),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
