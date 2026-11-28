from django.utils.safestring import mark_safe

from tenants.models import PlatformSetting
from tenants.promos import get_promotions
from tenants.themes import theme_css

from .models import Service, SiteSetting


def site_context(request):
    tenant = getattr(request, "tenant", None)
    ctx = {"platform": PlatformSetting.load(), "tenant": tenant}
    if request.path.startswith(("/dashboard", "/admin")) or tenant is None:
        return ctx  # dashboard adds its own tenant-specific context
    site = SiteSetting.for_tenant(tenant)
    ctx.update({
        "site": site,
        "theme_css": mark_safe(theme_css(tenant.theme)),
        "nav_services": Service.objects.filter(tenant=tenant, is_active=True),
        "whatsapp_url": site.whatsapp_link(f"আসসালামু আলাইকুম {site.name_bn}, আমি একটি বিষয়ে পরামর্শ নিতে চাই।"),
        "promo_topbar": get_promotions(tenant, "topbar"),
        # SEO: tell Google the one official address of every page.
        "canonical_url": (f"https://{tenant.domain}{request.path}" if tenant.domain
                          else request.build_absolute_uri(request.path)),
    })
    return ctx
