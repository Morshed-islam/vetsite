from django.contrib import admin
from django.utils.html import format_html

from .models import (
    BlogCategory, BlogPost, Booking, ContactMessage, Course, FarmSection,
    GalleryItem, Milestone, Product, Service, SiteSetting, Testimonial,
)

admin.site.site_header = "সুপার অ্যাডমিন (ব্যাকআপ প্যানেল)"
admin.site.site_title = "সুপার অ্যাডমিন"
admin.site.index_title = "ওয়েবসাইট ব্যবস্থাপনা"


class TenantScopedAdmin(admin.ModelAdmin):
    """Backup admin for the super admin. New content is added from /dashboard/ (which sets the doctor)."""

    def has_add_permission(self, request):
        return False

    def get_list_filter(self, request):
        return ("tenant",) + tuple(super().get_list_filter(request))


def thumb(obj, field="image"):
    img = getattr(obj, field, None)
    if img:
        return format_html('<img src="{}" style="height:40px;border-radius:6px">', img.url)
    return "—"


@admin.register(SiteSetting)
class SiteSettingAdmin(TenantScopedAdmin):
    fieldsets = (
        ("প্রোফাইল", {"fields": ("name_bn", "name_en", "degree", "roles", "tagline", "hero_text", "profile_photo")}),
        ("যোগাযোগ", {"fields": ("phone", "whatsapp", "email", "address", "facebook", "youtube")}),
        ("পেমেন্ট", {"fields": ("bkash_number", "nagad_number", "rocket_number", "payment_note")}),
        ("অর্জন / পরিসংখ্যান", {"fields": ("stat_students", "stat_farms", "stat_years", "stat_trainees")}),
    )

    list_display = ("name_bn", "tenant", "phone")


@admin.register(Service)
class ServiceAdmin(TenantScopedAdmin):
    list_display = ("title", "fee", "bookable", "order", "is_active")
    list_editable = ("fee", "bookable", "order", "is_active")
    search_fields = ("title",)


@admin.register(Course)
class CourseAdmin(TenantScopedAdmin):
    list_display = ("title", "mode", "price", "discount_price", "start_date", "enrollment_open", "is_active")
    list_editable = ("price", "discount_price", "enrollment_open", "is_active")
    list_filter = ("mode", "enrollment_open", "is_active")
    search_fields = ("title",)


@admin.register(FarmSection)
class FarmSectionAdmin(TenantScopedAdmin):
    list_display = ("title", "preview", "order")
    list_editable = ("order",)

    @admin.display(description="ছবি")
    def preview(self, obj):
        return thumb(obj)


@admin.register(Product)
class ProductAdmin(TenantScopedAdmin):
    list_display = ("name", "category", "price", "is_available", "is_active", "order")
    list_editable = ("price", "is_available", "is_active", "order")
    list_filter = ("is_available", "category")


@admin.register(BlogCategory)
class BlogCategoryAdmin(TenantScopedAdmin):
    list_display = ("name", "slug")


@admin.register(BlogPost)
class BlogPostAdmin(TenantScopedAdmin):
    list_display = ("title", "category", "is_published", "created_at")
    list_filter = ("is_published", "category")
    list_editable = ("is_published",)
    search_fields = ("title", "content")


@admin.register(Milestone)
class MilestoneAdmin(TenantScopedAdmin):
    list_display = ("year", "title", "kind", "order")
    list_editable = ("order",)
    list_filter = ("kind",)


@admin.register(Testimonial)
class TestimonialAdmin(TenantScopedAdmin):
    list_display = ("name", "designation", "rating", "is_active")
    list_editable = ("is_active",)


@admin.register(GalleryItem)
class GalleryItemAdmin(TenantScopedAdmin):
    list_display = ("title", "preview", "youtube_url", "order")
    list_editable = ("order",)

    @admin.display(description="ছবি")
    def preview(self, obj):
        return thumb(obj)


@admin.register(Booking)
class BookingAdmin(TenantScopedAdmin):
    list_display = (
        "code_display", "name", "phone", "item", "mode", "amount",
        "payment_method", "transaction_id", "status_badge", "created_at", "wa",
    )
    list_filter = ("status", "mode", "payment_method", "service", "course", "created_at")
    search_fields = ("name", "phone", "transaction_id")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    actions = ["mark_paid", "mark_confirmed", "mark_done", "mark_cancelled"]
    fieldsets = (
        ("গ্রাহক", {"fields": ("name", "phone", "district")}),
        ("বুকিং", {"fields": ("service", "course", "mode", "preferred_date", "animal_info", "message")}),
        ("পেমেন্ট", {"fields": ("amount", "payment_method", "transaction_id", "status", "admin_note", "created_at")}),
    )

    STATUS_COLORS = {
        "pending": "#d97706", "paid": "#2563eb", "confirmed": "#059669",
        "done": "#475569", "cancelled": "#dc2626",
    }

    @admin.display(description="বুকিং নং", ordering="id")
    def code_display(self, obj):
        return obj.code

    @admin.display(description="বিষয়")
    def item(self, obj):
        return obj.item_name

    @admin.display(description="স্ট্যাটাস", ordering="status")
    def status_badge(self, obj):
        return format_html(
            '<span style="background:{};color:#fff;padding:2px 10px;border-radius:99px;font-size:12px">{}</span>',
            self.STATUS_COLORS.get(obj.status, "#475569"), obj.get_status_display(),
        )

    @admin.display(description="WhatsApp")
    def wa(self, obj):
        num = "".join(ch for ch in obj.phone if ch.isdigit())
        if num.startswith("0"):
            num = "88" + num
        return format_html('<a href="https://wa.me/{}" target="_blank" rel="noopener">চ্যাট</a>', num)

    def _set(self, request, qs, status, label):
        n = qs.update(status=status)
        self.message_user(request, f"{n}টি বুকিং '{label}' করা হয়েছে।")

    @admin.action(description="পেমেন্ট হয়েছে চিহ্নিত করুন")
    def mark_paid(self, request, qs):
        self._set(request, qs, "paid", "পেমেন্ট হয়েছে")

    @admin.action(description="নিশ্চিত চিহ্নিত করুন")
    def mark_confirmed(self, request, qs):
        self._set(request, qs, "confirmed", "নিশ্চিত")

    @admin.action(description="সম্পন্ন চিহ্নিত করুন")
    def mark_done(self, request, qs):
        self._set(request, qs, "done", "সম্পন্ন")

    @admin.action(description="বাতিল করুন")
    def mark_cancelled(self, request, qs):
        self._set(request, qs, "cancelled", "বাতিল")


@admin.register(ContactMessage)
class ContactMessageAdmin(TenantScopedAdmin):
    list_display = ("name", "phone", "subject", "is_read", "created_at")
    list_filter = ("is_read",)
    list_editable = ("is_read",)
    search_fields = ("name", "phone", "message")
