"""Super admin (platform owner) pages: doctors/clients, revenue, promotions, developer credit."""
from datetime import timedelta

from django.contrib import messages
from django.db import transaction
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from main.models import Booking
from tenants.models import Membership, PlatformLead, PlatformSetting, Promotion, PromotionClick, Tenant
from tenants.provision import create_doctor

from .access import ACTING_KEY, safe_next, superadmin_required
from .forms import DoctorAccountForm, PlatformSettingForm, TenantForm


@superadmin_required
def platform_home(request):
    today = timezone.localdate()
    tenants = Tenant.objects.annotate(n_bookings=Count("bookings")).order_by("-created_at")
    active = tenants.filter(is_active=True)
    since = timezone.now() - timedelta(days=30)
    return render(request, "dashboard/platform_home.html", {
        "stats": {
            "tenants": tenants.count(),
            "active": active.count(),
            "mrr": active.aggregate(s=Sum("monthly_fee"))["s"] or 0,
            "overdue": active.filter(paid_until__lt=today).count(),
            "bookings_30": Booking.objects.filter(created_at__gte=since).count(),
            "clicks_30": PromotionClick.objects.filter(created_at__gte=since).count(),
            "promos_live": Promotion.objects.filter(is_active=True).count(),
            "new_leads": PlatformLead.objects.filter(is_contacted=False).count(),
        },
        "expiring": active.filter(paid_until__isnull=False, paid_until__lte=today + timedelta(days=7)).order_by("paid_until"),
        "tenants": tenants[:8],
        "top_promos": Promotion.objects.order_by("-clicks")[:5],
    })


@superadmin_required
def platform_tenants(request):
    tenants = Tenant.objects.annotate(n_bookings=Count("bookings")).prefetch_related("members__user")
    return render(request, "dashboard/platform_tenants.html", {"tenants": tenants})


@superadmin_required
def platform_tenant_add(request):
    tform = TenantForm(request.POST or None, prefix="t")
    aform = DoctorAccountForm(request.POST or None, prefix="a")
    if request.method == "POST" and tform.is_valid() and aform.is_valid():
        data = dict(tform.cleaned_data)
        name, slug = data.pop("name"), data.pop("slug")
        tenant, _ = create_doctor(name=name, slug=slug, username=aform.cleaned_data["username"],
                                  password=aform.cleaned_data["password"], **data)
        messages.success(request, f"“{tenant.name}” তৈরি হয়েছে। লগইন: {aform.cleaned_data['username']}")
        return redirect("dashboard:platform_tenants")
    return render(request, "dashboard/platform_tenant_form.html", {"tform": tform, "aform": aform, "obj": None})


@superadmin_required
def platform_tenant_edit(request, pk):
    tenant = get_object_or_404(Tenant, pk=pk)
    membership = tenant.members.select_related("user").first()
    user = membership.user if membership else None
    tform = TenantForm(request.POST or None, instance=tenant, prefix="t")
    aform = DoctorAccountForm(request.POST or None, prefix="a", user=user,
                              initial={"username": user.username if user else ""})
    if request.method == "POST" and tform.is_valid() and aform.is_valid():
        with transaction.atomic():
            tform.save()
            pw = aform.cleaned_data.get("password")
            if user is None:
                if not pw:
                    aform.add_error("password", "নতুন অ্যাকাউন্টের জন্য পাসওয়ার্ড দিন।")
                    return render(request, "dashboard/platform_tenant_form.html",
                                  {"tform": tform, "aform": aform, "obj": tenant})
                from django.contrib.auth.models import User
                user = User.objects.create_user(aform.cleaned_data["username"], password=pw)
                Membership.objects.create(user=user, tenant=tenant)
            else:
                user.username = aform.cleaned_data["username"]
                if pw:
                    user.set_password(pw)
                user.save()
        messages.success(request, f"“{tenant.name}” আপডেট হয়েছে।" + (" পাসওয়ার্ড পরিবর্তন হয়েছে।" if pw else ""))
        return redirect("dashboard:platform_tenants")
    return render(request, "dashboard/platform_tenant_form.html", {
        "tform": tform, "aform": aform, "obj": tenant, "site_url": tenant.public_url(request),
    })


@superadmin_required
@require_POST
def platform_switch(request):
    tenant = get_object_or_404(Tenant, pk=request.POST.get("tenant"))
    request.session[ACTING_KEY] = tenant.pk
    messages.success(request, f"এখন “{tenant.name}”-এর ড্যাশবোর্ড পরিচালনা করছেন।")
    return redirect(safe_next(request) or "dashboard:home")


@superadmin_required
def platform_settings(request):
    form = PlatformSettingForm(request.POST or None, instance=PlatformSetting.load())
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "প্ল্যাটফর্ম সেটিংস সংরক্ষণ হয়েছে।")
        return redirect("dashboard:platform_settings")
    from django.conf import settings
    scheme = "https" if request.is_secure() else "http"
    port = "" if request.get_port() in ("80", "443") else f":{request.get_port()}"
    return render(request, "dashboard/platform_settings.html", {
        "form": form, "landing_url": f"{scheme}://{settings.PLATFORM_DOMAIN}{port}/",
    })
