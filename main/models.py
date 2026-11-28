from urllib.parse import quote

from django.db import models
from django.urls import reverse
from django.utils.text import slugify


SLUG_HELP = "URL-এর অংশ — ইংরেজিতে লিখুন (যেমন: farm-visit)। ফাঁকা রাখলে স্বয়ংক্রিয়ভাবে তৈরি হবে।"


def make_slug(instance, text):
    """Build a unique slug. Bangla titles slugify poorly, so admins should prefer English slugs."""
    base = slugify(text) or slugify(text, allow_unicode=True) or "item"
    base = base[:180]
    slug, n = base, 2
    model = type(instance)
    while model.objects.filter(tenant_id=instance.tenant_id, slug=slug).exclude(pk=instance.pk).exists():
        slug, n = f"{base}-{n}", n + 1
    return slug


def tenant_fk(related_name):
    return models.ForeignKey(
        "tenants.Tenant", on_delete=models.CASCADE, related_name=related_name, editable=False,
    )


def slug_unique_per_tenant(model_name):
    return [models.UniqueConstraint(fields=["tenant", "slug"], name=f"uniq_{model_name}_slug_per_tenant")]


def lines(text):
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


class SiteSetting(models.Model):
    """One row per doctor: profile, contact, payment info and About-page content."""

    tenant = models.OneToOneField("tenants.Tenant", on_delete=models.CASCADE, related_name="site", editable=False)
    name_bn = models.CharField("নাম (বাংলা)", max_length=120, default="ডা. আপনার নাম")
    name_en = models.CharField("নাম (English)", max_length=120, default="Dr. Your Name")
    degree = models.CharField("ডিগ্রি", max_length=120, default="DVM")
    roles = models.CharField("পরিচিতি লাইন", max_length=200, default="Veterinary Doctor | Consultant")
    hero_badge = models.CharField("হিরো ব্যাজ", max_length=120, default="ভেটেরিনারি চিকিৎসক")
    monogram = models.CharField("মনোগ্রাম (ছবি না থাকলে)", max_length=3, blank=True, help_text="যেমন: MK")
    tagline = models.CharField("ট্যাগলাইন", max_length=120, default="কৃষি | প্রাণী | মৎস্য")
    hero_text = models.TextField(
        "হিরো টেক্সট",
        default="আধুনিক প্রাণিসম্পদ ব্যবস্থাপনা, ভেটেরিনারি চিকিৎসা, খামারি প্রশিক্ষণ ও কৃষি উন্নয়নে আপনার বিশ্বস্ত সহযোগী।",
    )
    profile_photo = models.ImageField("প্রোফাইল ছবি", upload_to="site/", blank=True)

    phone = models.CharField("ফোন", max_length=20, default="01700000000")
    whatsapp = models.CharField(
        "WhatsApp নম্বর (দেশের কোডসহ, যেমন 8801700000000)", max_length=20, default="8801700000000"
    )
    email = models.EmailField("ইমেইল", blank=True)
    address = models.CharField("ঠিকানা", max_length=200, default="বাংলাদেশ")
    facebook = models.URLField("Facebook লিংক", blank=True)
    youtube = models.URLField("YouTube লিংক", blank=True)

    bkash_number = models.CharField("বিকাশ নম্বর", max_length=20, blank=True, default="01700000000")
    nagad_number = models.CharField("নগদ নম্বর", max_length=20, blank=True, default="01700000000")
    rocket_number = models.CharField("রকেট নম্বর", max_length=20, blank=True)
    payment_note = models.TextField(
        "পেমেন্ট নির্দেশনা",
        default="নিচের যেকোনো নম্বরে Send Money করুন, তারপর WhatsApp-এ ট্রানজেকশন আইডি ও বুকিং নম্বর পাঠিয়ে নিশ্চিত করুন।",
    )

    stat_students = models.PositiveIntegerField("উপকৃত শিক্ষার্থী", default=20000)
    stat_farms = models.PositiveIntegerField("পরিদর্শিত খামার", default=5000)
    stat_years = models.PositiveIntegerField("বছরের অভিজ্ঞতা", default=7)
    stat_trainees = models.PositiveIntegerField("প্রশিক্ষিত খামারি", default=1000)

    # About page
    about_intro = models.TextField("পরিচিতি (আমার সম্পর্কে)", blank=True,
                                   help_text="প্রতিটি অনুচ্ছেদের মাঝে একটি ফাঁকা লাইন দিন।")
    about_mission = models.TextField("কাজের মূল লক্ষ্য", blank=True)
    consultancy_areas = models.TextField("পরামর্শসেবার ক্ষেত্র (প্রতি লাইনে একটি)", blank=True)
    vision_intro = models.CharField("ভবিষ্যৎ লক্ষ্য — ভূমিকা", max_length=300, blank=True)
    vision_points = models.TextField("ভবিষ্যৎ পরিকল্পনা (প্রতি লাইনে: শিরোনাম | বিবরণ)", blank=True)
    mission_points = models.TextField("লক্ষ্য ও দর্শন (প্রতি লাইনে একটি)", blank=True)
    book_title = models.CharField("বইয়ের নাম", max_length=150, blank=True)
    book_cover_text = models.CharField("বইয়ের কভারের লেখা", max_length=60, blank=True)
    book_description = models.TextField("বইয়ের বিবরণ", blank=True)
    farm_title = models.CharField("খামার পেজের শিরোনাম", max_length=120, default="আমাদের খামার")
    farm_subtitle = models.CharField("খামার পেজের উপশিরোনাম", max_length=255, blank=True)

    class Meta:
        verbose_name = "সাইট সেটিংস"
        verbose_name_plural = "সাইট সেটিংস"

    def __str__(self):
        return f"সাইট সেটিংস — {self.name_bn}"

    @classmethod
    def for_tenant(cls, tenant):
        obj, _ = cls.objects.get_or_create(tenant=tenant, defaults={"name_bn": tenant.name, "name_en": tenant.name})
        return obj

    @property
    def initials(self):
        if self.monogram:
            return self.monogram
        words = [w for w in self.name_en.replace(".", " ").split() if w.lower() not in ("dr", "md", "mohammad", "mst")]
        return "".join(w[0] for w in words[:2]).upper() or "DR"

    @property
    def about_paragraphs(self):
        return [p.strip() for p in (self.about_intro or "").split("\n\n") if p.strip()]

    @property
    def consultancy_list(self):
        return lines(self.consultancy_areas)

    @property
    def mission_list(self):
        return lines(self.mission_points)

    @property
    def vision_list(self):
        out = []
        for line in lines(self.vision_points):
            title, _, desc = line.partition("|")
            out.append((title.strip(), desc.strip()))
        return out

    def whatsapp_link(self, text=""):
        num = "".join(ch for ch in self.whatsapp if ch.isdigit())
        return f"https://wa.me/{num}" + (f"?text={quote(text)}" if text else "")


class Service(models.Model):
    tenant = tenant_fk("services")
    ICONS = [
        ("bi-mortarboard", "কোর্স / শিক্ষা"),
        ("bi-house-heart", "খামার"),
        ("bi-heart-pulse", "চিকিৎসা"),
        ("bi-chat-dots", "পরামর্শ"),
        ("bi-tree", "এগ্রো ফার্ম"),
        ("bi-tools", "সেটআপ"),
        ("bi-clipboard2-pulse", "ক্লিপবোর্ড"),
    ]
    title = models.CharField("সেবার নাম", max_length=120)
    slug = models.SlugField(max_length=200, allow_unicode=True, blank=True, help_text=SLUG_HELP)
    icon = models.CharField("আইকন", max_length=40, choices=ICONS, default="bi-heart-pulse")
    short_description = models.CharField("সংক্ষিপ্ত বিবরণ", max_length=255)
    details = models.TextField("বিস্তারিত (প্রতি লাইনে একটি বিষয়)", blank=True)
    body = models.TextField("বিস্তারিত বর্ণনা", blank=True)
    image = models.ImageField("ছবি", upload_to="services/", blank=True)
    fee = models.PositiveIntegerField("ফি (৳) — ০ হলে 'আলোচনা সাপেক্ষে'", default=0)
    bookable = models.BooleanField("বুকিং করা যাবে", default=True)
    order = models.PositiveIntegerField("ক্রম", default=0)
    is_active = models.BooleanField("সক্রিয়", default=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "সেবা"
        verbose_name_plural = "সেবাসমূহ"
        constraints = slug_unique_per_tenant("service")

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_slug(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("service_detail", args=[self.slug])

    @property
    def detail_points(self):
        return [line.strip() for line in self.details.splitlines() if line.strip()]


class Course(models.Model):
    tenant = tenant_fk("courses")
    MODE = [("online", "অনলাইন"), ("offline", "সরাসরি"), ("recorded", "রেকর্ডেড")]
    title = models.CharField("কোর্সের নাম", max_length=200)
    slug = models.SlugField(max_length=200, allow_unicode=True, blank=True, help_text=SLUG_HELP)
    short_description = models.CharField("সংক্ষিপ্ত বিবরণ", max_length=255)
    description = models.TextField("বিস্তারিত", blank=True)
    curriculum = models.TextField("সিলেবাস (প্রতি লাইনে একটি বিষয়)", blank=True)
    image = models.ImageField("ছবি", upload_to="courses/", blank=True)
    mode = models.CharField("মাধ্যম", max_length=20, choices=MODE, default="online")
    duration = models.CharField("সময়কাল", max_length=60, blank=True, default="৪ সপ্তাহ")
    total_classes = models.PositiveIntegerField("মোট ক্লাস", default=12)
    price = models.PositiveIntegerField("কোর্স ফি (৳)", default=0)
    discount_price = models.PositiveIntegerField("ছাড়ে মূল্য (৳)", null=True, blank=True)
    start_date = models.DateField("শুরুর তারিখ", null=True, blank=True)
    enrollment_open = models.BooleanField("ভর্তি চলছে", default=True)
    is_active = models.BooleanField("সক্রিয়", default=True)
    order = models.PositiveIntegerField("ক্রম", default=0)

    class Meta:
        ordering = ["order", "-id"]
        verbose_name = "কোর্স"
        verbose_name_plural = "অনলাইন কোর্স"
        constraints = slug_unique_per_tenant("course")

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_slug(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("course_detail", args=[self.slug])

    @property
    def final_price(self):
        return self.discount_price if self.discount_price else self.price

    @property
    def curriculum_points(self):
        return [line.strip() for line in self.curriculum.splitlines() if line.strip()]


class FarmSection(models.Model):
    """Blocks shown on the 'আমাদের খামার' (Dr. Kajol Agro Farm) page."""

    tenant = tenant_fk("farm_sections")
    title = models.CharField("শিরোনাম", max_length=150)
    text = models.TextField("বর্ণনা")
    image = models.ImageField("ছবি", upload_to="farm/", blank=True)
    order = models.PositiveIntegerField("ক্রম", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "খামার সেকশন"
        verbose_name_plural = "আমাদের খামার"

    def __str__(self):
        return self.title


class ExpertiseCard(models.Model):
    """'পেশাগত জীবন ও কর্মযাত্রা' cards on the About page."""

    tenant = tenant_fk("expertise_cards")
    title = models.CharField("শিরোনাম", max_length=150)
    text = models.TextField("বিবরণ")
    icon = models.CharField("আইকন", max_length=40, default="bi-heart-pulse", choices=[
        ("bi-easel", "শিক্ষকতা"), ("bi-heart-pulse", "চিকিৎসা"), ("bi-laptop", "অনলাইন"),
        ("bi-tree", "খামার"), ("bi-youtube", "ভিডিও"), ("bi-journal-text", "লেখালেখি"),
        ("bi-people", "প্রশিক্ষণ"), ("bi-award", "অর্জন"),
    ])
    order = models.PositiveIntegerField("ক্রম", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "পেশাগত কর্মক্ষেত্র"
        verbose_name_plural = "পেশাগত কর্মযাত্রা"

    def __str__(self):
        return self.title


class Product(models.Model):
    tenant = tenant_fk("products")
    name = models.CharField("পণ্যের নাম", max_length=150)
    category = models.CharField("ক্যাটাগরি", max_length=80, blank=True)
    description = models.TextField("বিবরণ", blank=True)
    image = models.ImageField("ছবি", upload_to="products/", blank=True)
    price = models.PositiveIntegerField("মূল্য (৳)", null=True, blank=True)
    is_available = models.BooleanField("পাওয়া যাচ্ছে", default=False)
    is_active = models.BooleanField("সাইটে দেখাবে", default=True)
    order = models.PositiveIntegerField("ক্রম", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "পণ্য"
        verbose_name_plural = "প্রোডাক্টস"

    def __str__(self):
        return self.name


class BlogCategory(models.Model):
    tenant = tenant_fk("blog_categories")
    name = models.CharField("নাম", max_length=80)
    slug = models.SlugField(max_length=100, allow_unicode=True, blank=True, help_text=SLUG_HELP)

    class Meta:
        verbose_name = "ব্লগ ক্যাটাগরি"
        verbose_name_plural = "ব্লগ ক্যাটাগরি"
        constraints = slug_unique_per_tenant("blogcategory")

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_slug(self, self.name)
        super().save(*args, **kwargs)


class BlogPost(models.Model):
    tenant = tenant_fk("blog_posts")
    title = models.CharField("শিরোনাম", max_length=200)
    slug = models.SlugField(max_length=200, allow_unicode=True, blank=True, help_text=SLUG_HELP)
    category = models.ForeignKey(
        BlogCategory, verbose_name="ক্যাটাগরি", on_delete=models.SET_NULL, null=True, blank=True
    )
    excerpt = models.CharField("সারসংক্ষেপ", max_length=300)
    content = models.TextField("লেখা")
    image = models.ImageField("কভার ছবি", upload_to="blog/", blank=True)
    is_published = models.BooleanField("প্রকাশিত", default=True)
    created_at = models.DateTimeField("তারিখ", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "ব্লগ পোস্ট"
        verbose_name_plural = "ব্লগ ও আর্টিকেল"
        constraints = slug_unique_per_tenant("blogpost")

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_slug(self, self.title)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog_detail", args=[self.slug])


class Milestone(models.Model):
    """Timeline entries on the About page (education & career)."""

    tenant = tenant_fk("milestones")
    KIND = [("education", "শিক্ষা"), ("career", "পেশা")]
    kind = models.CharField("ধরন", max_length=20, choices=KIND, default="education")
    year = models.CharField("সাল", max_length=30)
    title = models.CharField("শিরোনাম", max_length=200)
    description = models.TextField("বিবরণ", blank=True)
    order = models.PositiveIntegerField("ক্রম", default=0)

    class Meta:
        ordering = ["kind", "order", "id"]
        verbose_name = "মাইলফলক"
        verbose_name_plural = "শিক্ষা ও কর্মজীবন"

    def __str__(self):
        return f"{self.year} — {self.title}"


class Testimonial(models.Model):
    tenant = tenant_fk("testimonials")
    name = models.CharField("নাম", max_length=100)
    designation = models.CharField("পরিচয় / এলাকা", max_length=120, blank=True)
    message = models.TextField("মতামত")
    rating = models.PositiveSmallIntegerField("রেটিং (১-৫)", default=5)
    photo = models.ImageField("ছবি", upload_to="testimonials/", blank=True)
    is_active = models.BooleanField("সাইটে দেখাবে", default=True)

    class Meta:
        verbose_name = "রিভিউ"
        verbose_name_plural = "রিভিউ / মতামত"

    def __str__(self):
        return self.name


class GalleryItem(models.Model):
    tenant = tenant_fk("gallery_items")
    title = models.CharField("শিরোনাম", max_length=150)
    image = models.ImageField("ছবি", upload_to="gallery/", blank=True)
    youtube_url = models.URLField("YouTube ভিডিও লিংক", blank=True)
    order = models.PositiveIntegerField("ক্রম", default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "গ্যালারি আইটেম"
        verbose_name_plural = "ছবি ও ভিডিও গ্যালারি"

    def __str__(self):
        return self.title

    @property
    def youtube_id(self):
        url = self.youtube_url
        if not url:
            return ""
        for marker in ("v=", "youtu.be/", "embed/", "shorts/"):
            if marker in url:
                return url.split(marker, 1)[1].split("&")[0].split("?")[0].split("/")[0]
        return ""


class Booking(models.Model):
    """A consultation / farm visit / treatment / course booking. Payment is confirmed over WhatsApp."""

    tenant = tenant_fk("bookings")
    MODE = [("online", "অনলাইন (ভিডিও/ফোন)"), ("direct", "সরাসরি / চেম্বার"), ("farm", "খামারে গিয়ে")]
    PAYMENT = [("bkash", "বিকাশ"), ("nagad", "নগদ"), ("rocket", "রকেট"), ("cash", "সরাসরি / ক্যাশ")]
    STATUS = [
        ("pending", "পেমেন্ট বাকি"),
        ("paid", "পেমেন্ট হয়েছে"),
        ("confirmed", "নিশ্চিত"),
        ("done", "সম্পন্ন"),
        ("cancelled", "বাতিল"),
    ]

    name = models.CharField("নাম", max_length=120)
    phone = models.CharField("মোবাইল", max_length=20)
    district = models.CharField("জেলা / এলাকা", max_length=120, blank=True)
    service = models.ForeignKey(
        Service, verbose_name="সেবা", on_delete=models.SET_NULL, null=True, blank=True
    )
    course = models.ForeignKey(
        Course, verbose_name="কোর্স", on_delete=models.SET_NULL, null=True, blank=True
    )
    mode = models.CharField("মাধ্যম", max_length=20, choices=MODE, default="online")
    preferred_date = models.DateField("পছন্দের তারিখ", null=True, blank=True)
    animal_info = models.CharField("পশুর ধরন / সংখ্যা", max_length=200, blank=True)
    message = models.TextField("সমস্যা / বিস্তারিত", blank=True)
    amount = models.PositiveIntegerField("টাকার পরিমাণ (৳)", default=0)
    payment_method = models.CharField("পেমেন্ট মাধ্যম", max_length=20, choices=PAYMENT, default="bkash")
    transaction_id = models.CharField("ট্রানজেকশন আইডি", max_length=60, blank=True)
    status = models.CharField("স্ট্যাটাস", max_length=20, choices=STATUS, default="pending")
    admin_note = models.TextField("অ্যাডমিন নোট", blank=True)
    created_at = models.DateTimeField("বুকিংয়ের সময়", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "বুকিং"
        verbose_name_plural = "বুকিং ও পেমেন্ট"

    def __str__(self):
        return f"{self.code} — {self.name}"

    @property
    def code(self):
        return f"{self.tenant.booking_prefix}{self.pk:05d}" if self.pk else "—"

    @property
    def item_name(self):
        if self.course:
            return f"কোর্স: {self.course.title}"
        if self.service:
            return self.service.title
        return "সাধারণ পরামর্শ"

    def whatsapp_message(self):
        amount = f"৳{self.amount:,}".translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")) if self.amount else "আলোচনা সাপেক্ষে"
        return (
            f"আসসালামু আলাইকুম {self.tenant.site.name_bn},\n"
            f"আমি একটি বুকিং করেছি।\n"
            f"বুকিং নং: {self.code}\n"
            f"নাম: {self.name}\n"
            f"মোবাইল: {self.phone}\n"
            f"বিষয়: {self.item_name}\n"
            f"মাধ্যম: {self.get_mode_display()}\n"
            f"পরিমাণ: {amount}\n"
            f"পেমেন্ট: {self.get_payment_method_display()}\n"
            f"ট্রানজেকশন আইডি: {self.transaction_id or '(পেমেন্টের পর দিচ্ছি)'}"
        )


class ContactMessage(models.Model):
    tenant = tenant_fk("contact_messages")
    name = models.CharField("নাম", max_length=120)
    phone = models.CharField("মোবাইল", max_length=20)
    subject = models.CharField("বিষয়", max_length=200, blank=True)
    message = models.TextField("বার্তা")
    is_read = models.BooleanField("পড়া হয়েছে", default=False)
    created_at = models.DateTimeField("সময়", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "বার্তা"
        verbose_name_plural = "যোগাযোগ বার্তা"

    def __str__(self):
        return f"{self.name} — {self.subject}"
