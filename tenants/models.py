from django.conf import settings
from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone

from .themes import THEME_CHOICES


class Tenant(models.Model):
    """One doctor = one website (SaaS client)."""

    PLANS = [
        ("free", "ফ্রি (বিজ্ঞাপনসহ)"),
        ("basic", "বেসিক"),
        ("pro", "প্রো (বিজ্ঞাপনমুক্ত)"),
    ]

    name = models.CharField("ডাক্তার / ক্লায়েন্টের নাম", max_length=150)
    slug = models.SlugField(
        "সাবডোমেইন", max_length=60, unique=True,
        help_text="ইংরেজি ছোট হাতের অক্ষর, যেমন: kajol → kajol.yourplatform.com",
    )
    domain = models.CharField(
        "নিজস্ব ডোমেইন", max_length=200, blank=True, unique=True, null=True,
        help_text="যেমন: drmehedihasankajol.com (www ছাড়া)। না থাকলে ফাঁকা রাখুন।",
    )
    theme = models.CharField("থিম", max_length=20, choices=THEME_CHOICES, default="emerald")
    booking_prefix = models.CharField("বুকিং নম্বরের প্রিফিক্স", max_length=4, default="BK")

    plan = models.CharField("প্ল্যান", max_length=10, choices=PLANS, default="free")
    monthly_fee = models.PositiveIntegerField("মাসিক ফি (৳)", default=0)
    paid_until = models.DateField("পেমেন্ট কার্যকর পর্যন্ত", null=True, blank=True)
    is_active = models.BooleanField("সাইট চালু", default=True)
    show_promotions = models.BooleanField("ওয়েবসাইটে প্রমোশন দেখাবে", default=True)
    show_developer_credit = models.BooleanField("ডেভেলপার ক্রেডিট দেখাবে", default=True)

    contact_phone = models.CharField("ক্লায়েন্টের ফোন", max_length=20, blank=True)
    notes = models.TextField("নোট (শুধু সুপার অ্যাডমিন)", blank=True)
    created_at = models.DateTimeField("তৈরি", auto_now_add=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "ডাক্তার / ক্লায়েন্ট"
        verbose_name_plural = "ডাক্তার / ক্লায়েন্ট"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        self.domain = (self.domain or "").strip().lower().removeprefix("www.") or None
        self.booking_prefix = (self.booking_prefix or "BK").upper()
        super().save(*args, **kwargs)

    @property
    def is_overdue(self):
        return bool(self.paid_until and self.paid_until < timezone.localdate())

    @property
    def days_left(self):
        return (self.paid_until - timezone.localdate()).days if self.paid_until else None

    def public_url(self, request=None):
        scheme = "https" if request is None or request.is_secure() else "http"
        if self.domain:
            host = self.domain
        else:
            host = f"{self.slug}.{settings.PLATFORM_DOMAIN}"
        port = ""
        if request is not None:
            p = request.get_port()
            if p not in ("80", "443"):
                port = f":{p}"
        return f"{scheme}://{host}{port}/"


class Membership(models.Model):
    """Links a doctor's login to their tenant. Super admins (is_superuser) don't need one."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="membership")
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="members")

    class Meta:
        verbose_name = "ডাক্তার অ্যাকাউন্ট"
        verbose_name_plural = "ডাক্তার অ্যাকাউন্ট"

    def __str__(self):
        return f"{self.user.username} → {self.tenant}"


class PlatformSetting(models.Model):
    """Platform-wide (super admin only) settings, e.g. developer credit."""

    developer_name_bn = models.CharField("ডেভেলপারের নাম (বাংলা)", max_length=100, default="মোর্শেদুল ইসলাম")
    developer_name_en = models.CharField("ডেভেলপারের নাম (English)", max_length=100, default="Morshedul Islam")
    developer_title = models.CharField("পদবি", max_length=100, default="Software Engineer")
    developer_facebook = models.URLField("Facebook লিংক", blank=True)
    developer_phone = models.CharField("ফোন নম্বর", max_length=20, blank=True)
    developer_whatsapp = models.CharField("WhatsApp (দেশের কোডসহ)", max_length=20, blank=True)
    developer_website = models.URLField("ওয়েবসাইট", blank=True)
    platform_name = models.CharField("প্ল্যাটফর্মের নাম", max_length=100, default="VetSite Pro")

    # Landing page (platform's own domain)
    landing_headline = models.CharField(
        "ল্যান্ডিং — শিরোনাম", max_length=200,
        default="ভেটেরিনারি ডাক্তারদের জন্য প্রফেশনাল ওয়েবসাইট",
    )
    landing_subtitle = models.TextField(
        "ল্যান্ডিং — উপশিরোনাম",
        default="অনলাইন অ্যাপয়েন্টমেন্ট, বিকাশ/নগদ পেমেন্ট, কোর্স, ব্লগ আর নিজের অ্যাডমিন ড্যাশবোর্ড — "
                "সব এক জায়গায়। কোডিং ছাড়াই আজই আপনার নিজের ওয়েবসাইট চালু করুন।",
    )
    demo_url = models.URLField("লাইভ ডেমো লিংক", blank=True,
                               help_text="ফাঁকা রাখলে ডিফল্ট ডাক্তারের সাইট ডেমো হিসেবে দেখাবে।")
    price_free_note = models.CharField("ফ্রি প্ল্যানের নোট", max_length=100, default="সাইটে স্পনসরড বিজ্ঞাপন থাকবে")
    price_basic = models.PositiveIntegerField("বেসিক প্ল্যান (৳/মাস)", default=500)
    price_pro = models.PositiveIntegerField("প্রো প্ল্যান (৳/মাস)", default=1500)
    setup_fee = models.PositiveIntegerField("এককালীন সেটআপ ফি (৳) — ০ হলে দেখাবে না", default=0)

    class Meta:
        verbose_name = "প্ল্যাটফর্ম সেটিংস"
        verbose_name_plural = "প্ল্যাটফর্ম সেটিংস"

    def __str__(self):
        return "প্ল্যাটফর্ম সেটিংস"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Promotion(models.Model):
    """Super admin's own product ads, shown across doctors' websites/dashboards."""

    PLACEMENTS = [
        ("topbar", "ওয়েবসাইট — উপরের ঘোষণা বার"),
        ("card", "ওয়েবসাইট — স্পনসরড কার্ড (হোম ও সাইডবার)"),
        ("dashboard", "ডাক্তারের ড্যাশবোর্ড — ব্যানার"),
    ]

    title = models.CharField("শিরোনাম", max_length=150)
    text = models.CharField("বিবরণ", max_length=300, blank=True)
    image = models.ImageField("ছবি", upload_to="promotions/", blank=True)
    cta_label = models.CharField("বাটনের লেখা", max_length=40, default="বিস্তারিত দেখুন")
    url = models.URLField("লিংক (যেখানে নিয়ে যাবে)")
    placement = models.CharField("কোথায় দেখাবে", max_length=20, choices=PLACEMENTS, default="card")
    target_all = models.BooleanField("সব ডাক্তারের সাইটে", default=True)
    tenants = models.ManyToManyField(
        Tenant, verbose_name="নির্দিষ্ট ডাক্তার", blank=True,
        help_text="'সব ডাক্তারের সাইটে' বন্ধ থাকলে শুধু এখানে বাছাই করা সাইটে দেখাবে।",
    )
    starts_at = models.DateField("শুরু", null=True, blank=True)
    ends_at = models.DateField("শেষ", null=True, blank=True)
    priority = models.PositiveSmallIntegerField("অগ্রাধিকার (বেশি = আগে)", default=0)
    is_active = models.BooleanField("চালু", default=True)
    impressions = models.PositiveIntegerField("দেখা হয়েছে", default=0, editable=False)
    clicks = models.PositiveIntegerField("ক্লিক", default=0, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-priority", "-created_at"]
        verbose_name = "প্রমোশন"
        verbose_name_plural = "প্রমোশন / বিজ্ঞাপন"

    def __str__(self):
        return self.title

    @property
    def ctr(self):
        return round(self.clicks / self.impressions * 100, 1) if self.impressions else 0


class PromotionClick(models.Model):
    promotion = models.ForeignKey(Promotion, on_delete=models.CASCADE, related_name="click_log")
    tenant = models.ForeignKey(Tenant, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class PlatformLead(models.Model):
    """A doctor interested in buying a site (from the landing page form)."""

    PLANS = [("free", "ফ্রি"), ("basic", "বেসিক"), ("pro", "প্রো"), ("unsure", "এখনো ঠিক করিনি")]

    name = models.CharField("নাম", max_length=120)
    phone = models.CharField("মোবাইল", max_length=20)
    district = models.CharField("জেলা / এলাকা", max_length=120, blank=True)
    plan = models.CharField("আগ্রহী প্ল্যান", max_length=10, choices=PLANS, default="unsure")
    message = models.TextField("বার্তা", blank=True)
    is_contacted = models.BooleanField("যোগাযোগ করা হয়েছে", default=False)
    note = models.TextField("নোট (শুধু সুপার অ্যাডমিন)", blank=True)
    created_at = models.DateTimeField("সময়", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "আগ্রহী ডাক্তার"
        verbose_name_plural = "আগ্রহী ডাক্তার (লিড)"

    def __str__(self):
        return f"{self.name} ({self.phone})"
