"""Create a new doctor's site with sensible starter content."""
from django.contrib.auth.models import User
from django.db import transaction

from .models import Membership, Tenant

DEFAULT_SERVICES = [
    ("online-course", "অনলাইন কোর্স", "bi-mortarboard",
     "গবাদিপশু পালন, চিকিৎসা ব্যবস্থাপনা, মোটাতাজাকরণ ও দুগ্ধ খামার প্রশিক্ষণ।",
     "চলমান কোর্স ও ব্যাচ\nঅনলাইনে ভর্তি\nলাইভ ক্লাস\nক্লাস রেকর্ডিং", 0),
    ("farm-visit", "খামার ভিজিট", "bi-house-heart",
     "খামার পরিদর্শন, সমস্যা পর্যবেক্ষণ ও প্রয়োজনীয় পরামর্শ প্রদান।",
     "সরেজমিনে খামার পরিদর্শন\nশেড, খাদ্য ও পরিবেশ পর্যবেক্ষণ\nলিখিত পরামর্শ", 2000),
    ("surgery-treatment", "সার্জারি ও চিকিৎসা", "bi-heart-pulse",
     "গবাদিপশুর রোগ নির্ণয়, চিকিৎসা, প্রয়োজনীয় সার্জারি ও চিকিৎসা ব্যবস্থাপনা।",
     "রোগ নির্ণয় ও চিকিৎসা\nসার্জারি ও সিজারিয়ান\nপ্রজনন স্বাস্থ্য\nটিকা পরিকল্পনা", 0),
    ("veterinary-consultancy", "ভেটেরিনারি কনসালটেন্সি", "bi-chat-dots",
     "অনলাইন ও সরাসরি পশু চিকিৎসা, খামার পরিচালনা এবং স্বাস্থ্য ব্যবস্থাপনা বিষয়ে পরামর্শ।",
     "অনলাইন ভিডিও / ফোন পরামর্শ\nসরাসরি চেম্বারে পরামর্শ\nখাদ্য ও রেশন ব্যবস্থাপনা", 500),
    ("farm-setup-management", "খামার সেটআপ ও ব্যবস্থাপনা", "bi-tools",
     "নতুন খামার প্রতিষ্ঠা, শেড নির্মাণ, জাত নির্বাচন, খাদ্য পরিকল্পনা ও পূর্ণাঙ্গ ব্যবস্থাপনা।",
     "খামার পরিকল্পনা ও বাজেট\nশেডের নকশা\nউন্নত জাত নির্বাচন\nখাদ্য ও ঘাস চাষ পরিকল্পনা", 0),
]

DEFAULT_PRODUCTS = [
    ("গবাদিপশুর খাদ্য ও ফিড সাপ্লিমেন্ট", "ফিড"), ("খামার ব্যবস্থাপনার উপকরণ", "উপকরণ"),
    ("ভেটেরিনারি কেয়ার প্রোডাক্ট", "কেয়ার"), ("ঘাসের বীজ ও কাটিং", "ঘাস"),
]


def provision_defaults(tenant):
    from main.models import Product, Service, SiteSetting

    site = SiteSetting.for_tenant(tenant)
    if not site.about_intro:
        site.about_intro = f"{tenant.name} একজন অভিজ্ঞ ভেটেরিনারি চিকিৎসক। (ড্যাশবোর্ড → সাইট সেটিংস থেকে এই লেখাটি পরিবর্তন করুন।)"
        site.consultancy_areas = "খামার পরিকল্পনা ও স্থাপনা\nউন্নত জাত নির্বাচন\nখাদ্য ও রেশন ব্যবস্থাপনা\nরোগ প্রতিরোধ ও স্বাস্থ্য ব্যবস্থাপনা"
        site.mission_points = "নিরাপদ খাদ্য উৎপাদন\nদক্ষ খামারি তৈরি\nপ্রাণিসম্পদ খাতের উন্নয়ন"
        site.save()
    if not Service.objects.filter(tenant=tenant).exists():
        for i, (slug, title, icon, short, details, fee) in enumerate(DEFAULT_SERVICES):
            Service.objects.create(tenant=tenant, slug=slug, title=title, icon=icon,
                                   short_description=short, details=details, fee=fee, order=i)
    if not Product.objects.filter(tenant=tenant).exists():
        for i, (name, cat) in enumerate(DEFAULT_PRODUCTS):
            Product.objects.create(tenant=tenant, name=name, category=cat, order=i,
                                   description="শীঘ্রই এখানে পাওয়া যাবে।")
    return site


@transaction.atomic
def create_doctor(*, name, slug, username, password, **tenant_fields):
    tenant = Tenant.objects.create(name=name, slug=slug, **tenant_fields)
    user = User.objects.create_user(username=username, password=password, first_name=name[:150])
    Membership.objects.create(user=user, tenant=tenant)
    provision_defaults(tenant)
    return tenant, user
