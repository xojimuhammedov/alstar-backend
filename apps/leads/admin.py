from django.contrib import admin
from unfold.admin import ModelAdmin
from unfold.decorators import action, display

from .models import Lead

STATUS_LABELS = {
    Lead.Status.NEW.label: "danger",
    Lead.Status.IN_PROGRESS.label: "warning",
    Lead.Status.DONE.label: "success",
    Lead.Status.REJECTED.label: "info",
}


@admin.register(Lead)
class LeadAdmin(ModelAdmin):
    list_display = (
        "created_at",
        "type",
        "name",
        "phone",
        "company",
        "product",
        "area_m2",
        "status_badge",
    )
    list_display_links = ("created_at", "name")
    list_filter = ("status", "type", "product", "language", "created_at")
    search_fields = ("name", "phone", "email", "company", "message")
    date_hierarchy = "created_at"
    list_select_related = ("product", "finish")
    actions = ["mark_in_progress", "mark_done"]
    # What the visitor sent is evidence — staff only change status and notes.
    readonly_fields = (
        "type",
        "name",
        "phone",
        "email",
        "company",
        "product",
        "finish",
        "area_m2",
        "message",
        "language",
        "page_url",
        "ip_address",
        "user_agent",
        "created_at",
        "updated_at",
    )
    fieldsets = [
        (
            "Ariza",
            {
                "fields": [
                    "type",
                    "name",
                    "phone",
                    "email",
                    "company",
                    "product",
                    "finish",
                    "area_m2",
                    "message",
                ]
            },
        ),
        ("Ishlov berish", {"fields": ["status", "manager_note"]}),
        (
            "Texnik ma'lumot",
            {
                "classes": ["collapse"],
                "fields": [
                    "language",
                    "page_url",
                    "ip_address",
                    "user_agent",
                    "created_at",
                    "updated_at",
                ],
            },
        ),
    ]

    def has_add_permission(self, request):
        return False

    @display(description="Holati", label=STATUS_LABELS)
    def status_badge(self, obj):
        return obj.get_status_display()

    @action(description="Ishlanmoqda deb belgilash")
    def mark_in_progress(self, request, queryset):
        updated = queryset.update(status=Lead.Status.IN_PROGRESS)
        self.message_user(request, f"{updated} ta ariza yangilandi.")

    @action(description="Yakunlangan deb belgilash")
    def mark_done(self, request, queryset):
        updated = queryset.update(status=Lead.Status.DONE)
        self.message_user(request, f"{updated} ta ariza yangilandi.")
