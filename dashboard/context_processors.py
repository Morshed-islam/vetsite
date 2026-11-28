from django.utils.safestring import mark_safe

from main.models import SiteSetting
from tenants.models import Tenant
from tenants.promos import get_promotions
from tenants.themes import theme_css


def dashboard_context(request):
    tenant = getattr(request, "dash_tenant", None)
    if not request.path.startswith("/dashboard") or tenant is None:
        return {}
    ctx = {
        "dash_tenant": tenant,
        "dash_site": SiteSetting.for_tenant(tenant),
        "theme_css": mark_safe(theme_css(tenant.theme)),
        "dash_site_url": tenant.public_url(request),
    }
    if request.user.is_superuser:
        ctx["all_tenants"] = Tenant.objects.only("pk", "name")
    else:
        ctx["dash_promos"] = get_promotions(tenant, "dashboard", limit=1)
    return ctx
