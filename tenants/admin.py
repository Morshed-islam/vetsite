from django.contrib import admin

from .models import Membership, PlatformLead, PlatformSetting, Promotion, PromotionClick, Tenant


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "domain", "plan", "monthly_fee", "paid_until", "is_active")
    list_filter = ("plan", "is_active")


admin.site.register(Membership)
admin.site.register(PlatformSetting)
admin.site.register(Promotion)
admin.site.register(PromotionClick)
admin.site.register(PlatformLead)
