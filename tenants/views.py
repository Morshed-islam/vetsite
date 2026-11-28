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


# ---------------------------------------------------------------- platform landing page
from django import forms  # noqa: E402
from django.contrib import messages  # noqa: E402
from django.shortcuts import redirect, render  # noqa: E402

from .models import PlatformLead, PlatformSetting  # noqa: E402
from .themes import THEMES  # noqa: E402


class LeadForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.HiddenInput)  # spam honeypot

    class Meta:
        model = PlatformLead
        fields = ["name", "phone", "district", "plan", "message"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "ডা. আপনার নাম"}),
            "phone": forms.TextInput(attrs={"placeholder": "01XXXXXXXXX", "inputmode": "tel"}),
            "district": forms.TextInput(attrs={"placeholder": "যেমন: রাজশাহী"}),
            "message": forms.Textarea(attrs={"rows": 3, "placeholder": "আপনার চেম্বার / সেবা সম্পর্কে কিছু লিখুন (ঐচ্ছিক)"}),
        }

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", "input")

    def clean_phone(self):
        from main.forms import clean_bd_phone
        return clean_bd_phone(self.cleaned_data.get("phone"))


FEATURES = [
    ("bi-calendar2-check", "অনলাইন অ্যাপয়েন্টমেন্ট", "রোগী বা খামারি ঘরে বসেই সেবা বুক করবেন, বুকিং নম্বরসহ।"),
    ("bi-whatsapp", "বিকাশ/নগদ + WhatsApp", "পেমেন্ট নম্বর দেখায়, এক ক্লিকে বুকিংয়ের সব তথ্যসহ WhatsApp মেসেজ।"),
    ("bi-speedometer2", "নিজের ড্যাশবোর্ড", "বুকিং, পেমেন্ট, বার্তা, আয়ের হিসাব — কোডিং ছাড়াই সব নিয়ন্ত্রণ।"),
    ("bi-mortarboard", "অনলাইন কোর্স", "খামারি প্রশিক্ষণ কোর্স, ফি, সিলেবাস ও ভর্তি — সব সাইটেই।"),
    ("bi-journal-richtext", "ব্লগ ও আর্টিকেল", "রোগ, চিকিৎসা ও খামার ব্যবস্থাপনা নিয়ে লিখুন — Google-এ খুঁজে পাবে।"),
    ("bi-palette", "৬টি থিম", "এক ক্লিকে রঙ বদলান — সাইট ও ড্যাশবোর্ড দুটোতেই।"),
    ("bi-globe2", "নিজস্ব ডোমেইন + HTTPS", "আপনার নামের ডোমেইনে সাইট, ফ্রি SSL সার্টিফিকেটসহ।"),
    ("bi-phone", "মোবাইল-ফ্রেন্ডলি", "মোবাইল, ট্যাবলেট, কম্পিউটার — সব স্ক্রিনে সুন্দর।"),
]

FAQS = [
    ("আমার কি কোডিং জানতে হবে?", "না। আমরা সাইট সেটআপ করে দিই, আপনি শুধু ড্যাশবোর্ড থেকে লেখা, ছবি, দাম ও বুকিং পরিচালনা করবেন।"),
    ("সাইট চালু হতে কত দিন লাগে?", "আপনার তথ্য (পরিচিতি, সেবা, ছবি) পেলে সাধারণত ১–২ দিনের মধ্যে সাইট লাইভ হয়ে যায়।"),
    ("নিজের নামে ডোমেইন ব্যবহার করা যাবে?", "হ্যাঁ। যেমন drYourName.com — ডোমেইন কিনে আমাদের জানালেই সংযুক্ত করে দেব, HTTPS সহ।"),
    ("রোগীরা কীভাবে টাকা দেবেন?", "বুকিংয়ের পর সাইট আপনার বিকাশ/নগদ নম্বর দেখায়; রোগী টাকা পাঠিয়ে এক ক্লিকে WhatsApp-এ ট্রানজেকশন আইডি পাঠান। আপনি ড্যাশবোর্ডে ‘পেমেন্ট পেয়েছি’ চাপবেন।"),
    ("ফ্রি প্ল্যানে কী পার্থক্য?", "ফ্রি প্ল্যানে সব ফিচার থাকে, তবে সাইটে আমাদের স্পনসরড বিজ্ঞাপন দেখায়। প্রো প্ল্যানে কোনো বিজ্ঞাপন নেই।"),
    ("পরে প্ল্যান পরিবর্তন করা যাবে?", "যেকোনো সময় — আপনার সব তথ্য যেমন আছে তেমনই থাকবে।"),
]


def landing(request):
    platform = PlatformSetting.load()
    form = LeadForm(request.POST or None)
    if request.method == "POST":
        if request.POST.get("website"):  # bot filled the hidden field
            return redirect("/")
        if form.is_valid():
            form.save()
            messages.success(request, "ধন্যবাদ! আমরা শীঘ্রই আপনার সাথে যোগাযোগ করব।")
            return redirect("/#contact")
    demo_url = platform.demo_url
    if not demo_url:
        demo = Tenant.objects.filter(slug=settings.DEFAULT_TENANT_SLUG, is_active=True).first()
        demo_url = demo.public_url(request) if demo else ""
    wa = "".join(c for c in platform.developer_whatsapp if c.isdigit())
    return render(request, "platform/landing.html", {
        "platform": platform,
        "form": form,
        "demo_url": demo_url,
        "features": FEATURES,
        "faqs": FAQS,
        "themes": THEMES,
        "wa_url": f"https://wa.me/{wa}?text=" + "আমি%20ভেট%20ওয়েবসাইট%20নিয়ে%20জানতে%20চাই" if wa else "",
        "site_count": Tenant.objects.filter(is_active=True).count(),
    })
