from django.conf import settings
from django.http import Http404, HttpResponsePermanentRedirect
from django.shortcuts import render

from .models import Tenant

# Paths that work even when a doctor's site is switched off (or on the platform's own domain).
ALWAYS_OPEN = ("/dashboard", "/admin", "/static", "/media", "/go/", "/internal/", "/healthz")


def canonical_redirect(request, tenant):
    """SEO: if a doctor has their own domain, send visitors on any other address
    (subdomain, www.) to it with a permanent redirect — one address per site for Google."""
    if not (settings.CANONICAL_REDIRECT and tenant and tenant.domain):
        return None
    if request.method not in ("GET", "HEAD") or request.path.startswith(ALWAYS_OPEN):
        return None
    if request.get_host().split(":")[0].lower() == tenant.domain:
        return None
    scheme = "https" if request.is_secure() else "http"
    return HttpResponsePermanentRedirect(f"{scheme}://{tenant.domain}{request.get_full_path()}")


def _clean(host):
    return host.split(":")[0].lower().removeprefix("www.")


def is_platform_host(host):
    """The platform's own domain (e.g. vetsitepro.deenagro.com) shows the VetSite Pro landing page."""
    return _clean(host) == settings.PLATFORM_DOMAIN.lower()


def resolve_tenant(host):
    host = _clean(host)
    tenant = Tenant.objects.filter(domain=host).first()
    if tenant:
        return tenant
    base = settings.PLATFORM_DOMAIN.lower()
    if host.endswith("." + base):
        sub = host[: -len(base) - 1]
        return Tenant.objects.filter(slug=sub).first()
    if host in ("127.0.0.1", "testserver"):  # local development shortcut
        default = Tenant.objects.filter(slug=settings.DEFAULT_TENANT_SLUG).first()
        return default or Tenant.objects.order_by("pk").first()
    return None


class TenantMiddleware:
    """Picks the doctor's site from the request host (custom domain or <slug>.PLATFORM_DOMAIN)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        host = request.get_host()
        request.is_platform_site = is_platform_host(host)
        request.tenant = None if request.is_platform_site else resolve_tenant(host)
        path = request.path
        if not path.startswith(ALWAYS_OPEN):
            if request.is_platform_site:
                if path not in ("/", "/thanks/"):
                    raise Http404("পেজটি পাওয়া যায়নি।")
            elif request.tenant is None:
                raise Http404("এই ঠিকানায় কোনো সাইট নেই।")
            elif not request.tenant.is_active:
                return render(request, "main/suspended.html", {"tenant": request.tenant}, status=503)
        redirect = canonical_redirect(request, request.tenant)
        if redirect:
            return redirect
        return self.get_response(request)
