"""
Config-driven registry: each entry turns a model into a full list / create / edit / delete
section of the custom dashboard. Add a model here and it appears in the sidebar.
"""
from main.models import (
    BlogCategory, BlogPost, Course, ExpertiseCard, FarmSection, GalleryItem, Milestone, Product,
    Service, Testimonial,
)
from tenants.models import PlatformLead, Promotion

# columns: (field_or_attr, label, kind) — kind: text | money | bool | image | badge | date
SECTIONS = {
    "services": dict(
        model=Service, title="সেবাসমূহ", icon="bi-grid-3x3-gap", group="কনটেন্ট",
        fields=["title", "slug", "icon", "short_description", "body", "details", "image", "fee", "bookable", "order", "is_active"],
        columns=[("image", "", "image"), ("title", "সেবা", "text"), ("fee", "ফি", "money"),
                 ("bookable", "বুকিং", "bool"), ("is_active", "সক্রিয়", "bool")],
        search=["title"], toggles=["is_active", "bookable"],
    ),
    "courses": dict(
        model=Course, title="অনলাইন কোর্স", icon="bi-mortarboard", group="কনটেন্ট",
        fields=["title", "slug", "short_description", "description", "curriculum", "image", "mode", "duration",
                "total_classes", "price", "discount_price", "start_date", "enrollment_open", "is_active", "order"],
        columns=[("image", "", "image"), ("title", "কোর্স", "text"), ("get_mode_display", "মাধ্যম", "badge"),
                 ("final_price", "মূল্য", "money"), ("enrollment_open", "ভর্তি", "bool"), ("is_active", "সক্রিয়", "bool")],
        search=["title"], toggles=["enrollment_open", "is_active"],
    ),
    "farm": dict(
        model=FarmSection, title="আমাদের খামার", icon="bi-tree", group="কনটেন্ট",
        fields=["title", "text", "image", "order"],
        columns=[("image", "", "image"), ("title", "শিরোনাম", "text"), ("order", "ক্রম", "text")],
        search=["title"],
    ),
    "products": dict(
        model=Product, title="প্রোডাক্টস", icon="bi-box-seam", group="কনটেন্ট",
        fields=["name", "category", "description", "image", "price", "is_available", "is_active", "order"],
        columns=[("image", "", "image"), ("name", "পণ্য", "text"), ("category", "ক্যাটাগরি", "badge"),
                 ("price", "মূল্য", "money"), ("is_available", "স্টকে", "bool"), ("is_active", "দেখাবে", "bool")],
        search=["name", "category"], toggles=["is_available", "is_active"],
    ),
    "blog": dict(
        model=BlogPost, title="ব্লগ পোস্ট", icon="bi-journal-richtext", group="ব্লগ",
        fields=["title", "slug", "category", "excerpt", "content", "image", "is_published"],
        columns=[("image", "", "image"), ("title", "শিরোনাম", "text"), ("category", "ক্যাটাগরি", "badge"),
                 ("created_at", "তারিখ", "date"), ("is_published", "প্রকাশিত", "bool")],
        search=["title", "content"], toggles=["is_published"],
    ),
    "categories": dict(
        model=BlogCategory, title="ব্লগ ক্যাটাগরি", icon="bi-tags", group="ব্লগ",
        fields=["name", "slug"],
        columns=[("name", "নাম", "text"), ("slug", "URL", "text")],
        search=["name"],
    ),
    "milestones": dict(
        model=Milestone, title="শিক্ষা ও কর্মজীবন", icon="bi-signpost-split", group="প্রোফাইল",
        fields=["kind", "year", "title", "description", "order"],
        columns=[("year", "সাল", "text"), ("title", "শিরোনাম", "text"), ("get_kind_display", "ধরন", "badge"), ("order", "ক্রম", "text")],
        search=["title"],
    ),
    "expertise": dict(
        model=ExpertiseCard, title="পেশাগত কর্মযাত্রা", icon="bi-briefcase", group="প্রোফাইল",
        fields=["title", "icon", "text", "order"],
        columns=[("title", "শিরোনাম", "text"), ("order", "ক্রম", "text")],
        search=["title", "text"],
    ),
    "testimonials": dict(
        model=Testimonial, title="রিভিউ", icon="bi-chat-quote", group="প্রোফাইল",
        fields=["name", "designation", "message", "rating", "photo", "is_active"],
        columns=[("photo", "", "image"), ("name", "নাম", "text"), ("designation", "পরিচয়", "text"),
                 ("rating", "রেটিং", "text"), ("is_active", "দেখাবে", "bool")],
        search=["name", "message"], toggles=["is_active"],
    ),
    "gallery": dict(
        model=GalleryItem, title="গ্যালারি", icon="bi-images", group="প্রোফাইল",
        fields=["title", "image", "youtube_url", "order"],
        columns=[("image", "", "image"), ("title", "শিরোনাম", "text"), ("youtube_url", "YouTube", "text"), ("order", "ক্রম", "text")],
        search=["title"],
    ),
}

# Super-admin-only section (not tied to one doctor).
SECTIONS["promotions"] = dict(
    model=Promotion, title="প্রমোশন / বিজ্ঞাপন", icon="bi-megaphone", group="প্ল্যাটফর্ম", scope="platform",
    fields=["title", "text", "image", "cta_label", "url", "placement", "target_all", "tenants",
            "starts_at", "ends_at", "priority", "is_active"],
    columns=[("image", "", "image"), ("title", "শিরোনাম", "text"), ("get_placement_display", "জায়গা", "badge"),
             ("impressions", "দেখা", "text"), ("clicks", "ক্লিক", "text"), ("ctr", "CTR %", "text"),
             ("is_active", "চালু", "bool")],
    search=["title", "text"], toggles=["is_active"],
)

SECTIONS["leads"] = dict(
    model=PlatformLead, title="আগ্রহী ডাক্তার (লিড)", icon="bi-person-raised-hand", group="প্ল্যাটফর্ম", scope="platform",
    fields=["name", "phone", "district", "plan", "message", "is_contacted", "note"],
    columns=[("name", "নাম", "text"), ("phone", "মোবাইল", "text"), ("get_plan_display", "প্ল্যান", "badge"),
             ("district", "জেলা", "text"), ("created_at", "তারিখ", "date"), ("is_contacted", "যোগাযোগ হয়েছে", "bool")],
    search=["name", "phone", "district"], toggles=["is_contacted"],
)

GROUP_ORDER = ["কনটেন্ট", "ব্লগ", "প্রোফাইল"]


def sidebar_groups():
    groups = {g: [] for g in GROUP_ORDER}
    for key, cfg in SECTIONS.items():
        if cfg.get("scope") == "platform":
            continue
        groups[cfg["group"]].append((key, cfg))
    return [(g, items) for g, items in groups.items() if items]
