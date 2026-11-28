"""Who may use the dashboard, and which doctor's data they are working on."""
from functools import wraps

from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme

from tenants.models import Tenant

ACTING_KEY = "acting_tenant_id"


def user_tenant(user):
    m = getattr(user, "membership", None)
    return m.tenant if m else None


def can_use_dashboard(user):
    return user.is_active and (user.is_superuser or user_tenant(user) is not None)


def current_tenant(request):
    """Doctor → their own site. Super admin → the site they switched to (default: this host's site)."""
    user = request.user
    if not user.is_superuser:
        return user_tenant(user)
    tid = request.session.get(ACTING_KEY)
    if tid:
        t = Tenant.objects.filter(pk=tid).first()
        if t:
            return t
    return getattr(request, "tenant", None) or Tenant.objects.order_by("pk").first()


def dashboard_required(view):
    @wraps(view)
    def inner(request, *a, **kw):
        if not request.user.is_authenticated:
            return redirect(f"/dashboard/login/?next={request.path}")
        if not can_use_dashboard(request.user):
            raise PermissionDenied
        request.dash_tenant = current_tenant(request)
        if request.dash_tenant is None and not view.__name__.startswith("platform"):
            return redirect("dashboard:platform_tenant_add")
        return view(request, *a, **kw)

    return inner


def superadmin_required(view):
    @wraps(view)
    def inner(request, *a, **kw):
        if not request.user.is_superuser:
            raise PermissionDenied
        return view(request, *a, **kw)

    return dashboard_required(inner)


def safe_next(request):
    nxt = request.POST.get("next", "")
    if nxt and url_has_allowed_host_and_scheme(nxt, allowed_hosts={request.get_host()}):
        return nxt
    return None
