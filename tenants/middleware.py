from django.conf import settings
from django.http import Http404
from django.shortcuts import render

from .models import Tenant

# Paths that work even when a doctor's site is switched off.
ALWAYS_OPEN = ("/dashboard", "/admin", "/static", "/media", "/go/", "/internal/", "/healthz")


def resolve_tenant(host):
    host = host.split(":")[0].lower().removeprefix("www.")
    tenant = Tenant.objects.filter(domain=host).first()
    if tenant:
        return tenant
    base = settings.PLATFORM_DOMAIN.lower()
    if host.endswith("." + base):
        sub = host[: -len(base) - 1]
        return Tenant.objects.filter(slug=sub).first()
    if host in (base, "localhost", "127.0.0.1", "testserver"):
        default = Tenant.objects.filter(slug=settings.DEFAULT_TENANT_SLUG).first()
        return default or Tenant.objects.order_by("pk").first()
    return None


class TenantMiddleware:
    """Picks the doctor's site from the request host (custom domain or <slug>.PLATFORM_DOMAIN)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.tenant = resolve_tenant(request.get_host())
        path = request.path
        if not path.startswith(ALWAYS_OPEN):
            if request.tenant is None:
                raise Http404("এই ঠিকানায় কোনো সাইট নেই।")
            if not request.tenant.is_active:
                return render(request, "main/suspended.html", {"tenant": request.tenant}, status=503)
        return self.get_response(request)
