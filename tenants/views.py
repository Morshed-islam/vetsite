from django.conf import settings
from django.http import HttpResponse, HttpResponseNotFound

from .models import Tenant


def tls_check(request):
    """Caddy on-demand TLS 'ask' endpoint: only issue certificates for hosts that belong to a doctor."""
    domain = (request.GET.get("domain") or "").lower().strip().removeprefix("www.")
    base = settings.PLATFORM_DOMAIN.lower()
    if not domain:
        return HttpResponseNotFound()
    if domain == base or Tenant.objects.filter(domain=domain).exists():
        return HttpResponse("ok")
    if domain.endswith("." + base) and Tenant.objects.filter(slug=domain[: -len(base) - 1]).exists():
        return HttpResponse("ok")
    return HttpResponseNotFound()


def healthz(request):
    return HttpResponse("ok")
