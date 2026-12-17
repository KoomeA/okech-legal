from django.contrib import admin
from django.utils.html import format_html
from unfold.admin import TabularInline
from unfold.decorators import display

from core.admin_base import BaseAdmin

from .models import PracticeArea, Sector, Service, TeamMember

SEO_FIELDSET = ("SEO", {"classes": ["tab"], "fields": ("seo_title", "seo_description")})


class ServiceInline(TabularInline):
    model = Service
    extra = 0
    fields = ("name", "description", "order")
    ordering_field = "order"
    hide_ordering_field = True
    tab = True


@admin.register(PracticeArea)
class PracticeAreaAdmin(BaseAdmin):
    list_display = ("name", "summary_short", "service_count", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "summary", "body")
    prepopulated_fields = {"slug": ("name",)}
    ordering_field = "order"
    hide_ordering_field = True
    inlines = [ServiceInline]
    fieldsets = (
        ("Content", {"classes": ["tab"], "fields": ("name", "slug", "icon", "summary", "body", "hero_image")}),
        ("Visibility", {"classes": ["tab"], "fields": ("is_active",)}),
        SEO_FIELDSET,
    )

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("services")

    @display(description="Summary")
    def summary_short(self, obj):
        return obj.summary[:90] + ("…" if len(obj.summary) > 90 else "")

    @display(description="Services")
    def service_count(self, obj):
        return len(obj.services.all())


@admin.register(Sector)
class SectorAdmin(BaseAdmin):
    list_display = ("name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "summary")
    prepopulated_fields = {"slug": ("name",)}
    ordering_field = "order"
    hide_ordering_field = True
    fieldsets = (
        ("Content", {"classes": ["tab"], "fields": ("name", "slug", "icon", "summary", "body")}),
        ("Visibility", {"classes": ["tab"], "fields": ("is_active",)}),
        SEO_FIELDSET,
    )


@admin.register(TeamMember)
class TeamMemberAdmin(BaseAdmin):
    list_display = ("portrait", "name", "role", "email", "is_active")
    list_display_links = ("portrait", "name")
    list_filter = ("is_active", "practice_areas")
    search_fields = ("name", "role", "email", "bio")
    prepopulated_fields = {"slug": ("name",)}
    autocomplete_fields = ("practice_areas",)
    ordering_field = "order"
    hide_ordering_field = True
    fieldsets = (
        ("Profile", {"classes": ["tab"], "fields": ("name", "slug", "role", "credentials", "photo", "summary", "bio")}),
        ("Contact", {"classes": ["tab"], "fields": ("email", "phone", "linkedin_url")}),
        ("Expertise", {"classes": ["tab"], "fields": ("practice_areas",)}),
        ("Visibility", {"classes": ["tab"], "fields": ("is_active",)}),
        SEO_FIELDSET,
    )

    @display(description="")
    def portrait(self, obj):
        if not obj.photo:
            return ""
        return format_html('<img src="{}" alt="" class="h-10 w-8 rounded-default object-cover">', obj.photo.url)
