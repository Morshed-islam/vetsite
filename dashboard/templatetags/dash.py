from django import template
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from dashboard.registry import sidebar_groups
from main.models import Booking, ContactMessage
from tenants.models import PlatformLead
from main.templatetags.bn import bn

register = template.Library()


@register.inclusion_tag("dashboard/_sidebar.html", takes_context=True)
def sidebar(context):
    request = context["request"]
    tenant = getattr(request, "dash_tenant", None)
    return {
        "request": request,
        "dash_site": context.get("dash_site"),
        "is_super": request.user.is_superuser,
        "new_leads": PlatformLead.objects.filter(is_contacted=False).count() if request.user.is_superuser else 0,
        "groups": sidebar_groups(),
        "pending": Booking.objects.filter(tenant=tenant, status="pending").count(),
        "unread": ContactMessage.objects.filter(tenant=tenant, is_read=False).count(),
        "current_key": (request.resolver_match.kwargs or {}).get("key"),
        "url_name": request.resolver_match.url_name,
    }


@register.simple_tag
def cell(obj, attr, kind):
    val = getattr(obj, attr, "")
    if callable(val):
        val = val()
    if kind == "image":
        if val:
            return format_html('<img class="thumb" src="{}" alt="">', val.url)
        return mark_safe('<span class="thumb thumb-empty"><i class="bi bi-image"></i></span>')
    if kind == "money":
        return format_html('<span class="mono">{}</span>', "৳" + bn(int(val)) if val else "—")
    if kind == "date":
        return val.strftime("%d %b %Y") if val else "—"
    if kind == "badge":
        return format_html('<span class="chip">{}</span>', val) if val else "—"
    if val in (None, ""):
        return "—"
    return str(val)


STATUS_CLASS = {"pending": "amber", "paid": "blue", "confirmed": "green", "done": "slate", "cancelled": "red"}


@register.simple_tag
def status_pill(booking):
    return format_html('<span class="pill pill-{}">{}</span>',
                       STATUS_CLASS.get(booking.status, "slate"), booking.get_status_display())


@register.filter
def get_attr(obj, name):
    return getattr(obj, name)
