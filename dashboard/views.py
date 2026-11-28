from datetime import timedelta
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncDate
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from main.models import Booking, ContactMessage, Course, SiteSetting
from tenants.themes import THEMES

from .access import dashboard_required, safe_next
from .forms import BookingEditForm, LoginForm, SiteSettingForm, form_for
from .registry import SECTIONS

PAID_STATUSES = ("paid", "confirmed", "done")


class LoginView(auth_views.LoginView):
    template_name = "dashboard/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class LogoutView(auth_views.LogoutView):
    next_page = "dashboard:login"


# ---------------------------------------------------------------- overview
@dashboard_required
def home(request):
    t = request.dash_tenant
    now = timezone.localtime()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    bookings = Booking.objects.filter(tenant=t)

    start = (now - timedelta(days=13)).date()
    per_day = dict(
        bookings.filter(created_at__date__gte=start)
        .annotate(d=TruncDate("created_at")).values("d").annotate(n=Count("id")).values_list("d", "n")
    )
    days = [start + timedelta(days=i) for i in range(14)]
    peak = max(per_day.values(), default=0) or 1
    chart = [{"day": d, "n": per_day.get(d, 0), "pct": round(per_day.get(d, 0) / peak * 100)} for d in days]

    status_counts = dict(bookings.values_list("status").annotate(n=Count("id")))
    status_rows = [(k, label, status_counts.get(k, 0)) for k, label in Booking.STATUS]
    top_services = (
        bookings.filter(service__isnull=False).values("service__title")
        .annotate(n=Count("id")).order_by("-n")[:5]
    )
    return render(request, "dashboard/home.html", {
        "kpi": {
            "total": bookings.count(),
            "pending": status_counts.get("pending", 0),
            "month_revenue": bookings.filter(status__in=PAID_STATUSES, created_at__gte=month_start)
                                     .aggregate(s=Sum("amount"))["s"] or 0,
            "month_bookings": bookings.filter(created_at__gte=month_start).count(),
            "unread": ContactMessage.objects.filter(tenant=t, is_read=False).count(),
            "courses": Course.objects.filter(tenant=t, is_active=True, enrollment_open=True).count(),
        },
        "chart": chart,
        "status_rows": status_rows,
        "top_services": top_services,
        "recent": bookings.select_related("service", "course", "tenant")[:7],
        "recent_messages": ContactMessage.objects.filter(tenant=t)[:4],
    })


# ---------------------------------------------------------------- bookings
@dashboard_required
def bookings(request):
    t = request.dash_tenant
    base = Booking.objects.filter(tenant=t)
    qs = base.select_related("service", "course", "tenant")
    status = request.GET.get("status", "")
    q = request.GET.get("q", "").strip()
    if status:
        qs = qs.filter(status=status)
    if q:
        num = q.upper().removeprefix(t.booking_prefix).lstrip("0")
        cond = Q(name__icontains=q) | Q(phone__icontains=q) | Q(transaction_id__icontains=q)
        if num.isdigit():
            cond |= Q(pk=int(num))
        qs = qs.filter(cond)
    counts = dict(base.values_list("status").annotate(n=Count("id")))
    tabs = [("", "সব", sum(counts.values()))] + [(k, l, counts.get(k, 0)) for k, l in Booking.STATUS]
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "dashboard/bookings.html", {
        "page": page, "tabs": tabs, "status": status, "q": q, "statuses": Booking.STATUS,
    })


@dashboard_required
def booking_detail(request, pk):
    t = request.dash_tenant
    b = get_object_or_404(Booking.objects.select_related("service", "course", "tenant"), pk=pk, tenant=t)
    form = BookingEditForm(request.POST or None, instance=b)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"বুকিং {b.code} আপডেট হয়েছে।")
        return redirect("dashboard:booking_detail", pk=b.pk)
    phone = "".join(c for c in b.phone if c.isdigit())
    if phone.startswith("0"):
        phone = "88" + phone
    reply = (f"আসসালামু আলাইকুম {b.name}, আপনার বুকিং {b.code} ({b.item_name}) "
             f"এর পেমেন্ট পেয়েছি। ধন্যবাদ। — {SiteSetting.for_tenant(t).name_bn}")
    return render(request, "dashboard/booking_detail.html", {
        "b": b, "form": form, "wa_customer": f"https://wa.me/{phone}?text={quote(reply)}",
    })


@dashboard_required
@require_POST
def booking_status(request, pk):
    b = get_object_or_404(Booking, pk=pk, tenant=request.dash_tenant)
    status = request.POST.get("status")
    if status in dict(Booking.STATUS):
        b.status = status
        b.save(update_fields=["status"])
        messages.success(request, f"{b.code}: স্ট্যাটাস '{b.get_status_display()}' করা হয়েছে।")
    return redirect(safe_next(request) or "dashboard:bookings")


@dashboard_required
@require_POST
def booking_delete(request, pk):
    b = get_object_or_404(Booking, pk=pk, tenant=request.dash_tenant)
    code = b.code
    b.delete()
    messages.success(request, f"বুকিং {code} মুছে ফেলা হয়েছে।")
    return redirect("dashboard:bookings")


# ---------------------------------------------------------------- messages
@dashboard_required
def inbox(request):
    qs = ContactMessage.objects.filter(tenant=request.dash_tenant)
    if request.GET.get("unread"):
        qs = qs.filter(is_read=False)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "dashboard/inbox.html", {"page": page, "only_unread": bool(request.GET.get("unread"))})


@dashboard_required
@require_POST
def inbox_action(request, pk):
    m = get_object_or_404(ContactMessage, pk=pk, tenant=request.dash_tenant)
    action = request.POST.get("action")
    if action == "toggle":
        m.is_read = not m.is_read
        m.save(update_fields=["is_read"])
    elif action == "delete":
        m.delete()
        messages.success(request, "বার্তা মুছে ফেলা হয়েছে।")
    return redirect(safe_next(request) or "dashboard:inbox")


# ---------------------------------------------------------------- settings & theme
SETTING_GROUPS = [
    ("প্রোফাইল", "bi-person-badge", ["name_bn", "name_en", "degree", "roles", "hero_badge", "monogram", "tagline", "hero_text", "profile_photo"]),
    ("যোগাযোগ", "bi-telephone", ["phone", "whatsapp", "email", "address", "facebook", "youtube"]),
    ("পেমেন্ট", "bi-wallet2", ["bkash_number", "nagad_number", "rocket_number", "payment_note"]),
    ("পরিসংখ্যান", "bi-bar-chart", ["stat_farms", "stat_students", "stat_trainees", "stat_years"]),
    ("আমার সম্পর্কে পেজ", "bi-file-person", ["about_intro", "about_mission", "consultancy_areas", "mission_points", "vision_intro", "vision_points"]),
    ("বই ও খামার পেজ", "bi-book", ["book_title", "book_cover_text", "book_description", "farm_title", "farm_subtitle"]),
]


@dashboard_required
def site_settings(request):
    site = SiteSetting.for_tenant(request.dash_tenant)
    form = SiteSettingForm(request.POST or None, request.FILES or None, instance=site)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "সাইট সেটিংস সংরক্ষণ হয়েছে।")
        return redirect("dashboard:settings")
    return render(request, "dashboard/settings.html", {
        "form": form,
        "groups": [(t, i, [form[f] for f in fs]) for t, i, fs in SETTING_GROUPS],
    })


@dashboard_required
def appearance(request):
    t = request.dash_tenant
    if request.method == "POST":
        theme = request.POST.get("theme")
        if theme in THEMES:
            t.theme = theme
            t.save(update_fields=["theme"])
            messages.success(request, f"থিম পরিবর্তন হয়েছে: {THEMES[theme]['label']}")
        return redirect("dashboard:appearance")
    return render(request, "dashboard/appearance.html", {"themes": THEMES})


# ---------------------------------------------------------------- generic CRUD
def _section(request, key):
    cfg = SECTIONS.get(key)
    if not cfg:
        raise Http404
    if cfg.get("scope") == "platform" and not request.user.is_superuser:
        raise Http404
    return cfg


def _scoped(request, cfg):
    qs = cfg["model"].objects.all()
    if cfg.get("scope") != "platform":
        qs = qs.filter(tenant=request.dash_tenant)
    return qs if qs.ordered else qs.order_by("-pk")


@dashboard_required
def section_list(request, key):
    cfg = _section(request, key)
    qs = _scoped(request, cfg)
    q = request.GET.get("q", "").strip()
    if q:
        cond = Q()
        for f in cfg["search"]:
            cond |= Q(**{f"{f}__icontains": q})
        qs = qs.filter(cond)
    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "dashboard/section_list.html", {"key": key, "cfg": cfg, "page": page, "q": q})


@dashboard_required
def section_edit(request, key, pk=None):
    cfg = _section(request, key)
    obj = get_object_or_404(_scoped(request, cfg), pk=pk) if pk else None
    platform = cfg.get("scope") == "platform"
    Form = form_for(cfg["model"], cfg["fields"], None if platform else request.dash_tenant)
    form = Form(request.POST or None, request.FILES or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        if not platform:
            saved.tenant = request.dash_tenant
        saved.save()
        form.save_m2m()
        messages.success(request, f"“{saved}” সংরক্ষণ হয়েছে।")
        if "add_another" in request.POST:
            return redirect("dashboard:section_add", key=key)
        return redirect("dashboard:section_list", key=key)
    view_url = obj.get_absolute_url() if obj and hasattr(obj, "get_absolute_url") else None
    return render(request, "dashboard/section_form.html", {
        "key": key, "cfg": cfg, "form": form, "obj": obj, "view_url": view_url,
    })


@dashboard_required
@require_POST
def section_delete(request, key, pk):
    cfg = _section(request, key)
    obj = get_object_or_404(_scoped(request, cfg), pk=pk)
    name = str(obj)
    obj.delete()
    messages.success(request, f"“{name}” মুছে ফেলা হয়েছে।")
    return redirect("dashboard:section_list", key=key)


@dashboard_required
@require_POST
def section_toggle(request, key, pk, field):
    cfg = _section(request, key)
    if field not in cfg.get("toggles", []):
        raise Http404
    obj = get_object_or_404(_scoped(request, cfg), pk=pk)
    setattr(obj, field, not getattr(obj, field))
    obj.save(update_fields=[field])
    return redirect(safe_next(request) or reverse("dashboard:section_list", args=[key]))
