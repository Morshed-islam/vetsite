from django.contrib import messages
from django.core.paginator import Paginator
from django.core.signing import BadSignature, Signer
from django.db.models import F
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from tenants.models import Promotion, PromotionClick
from tenants.promos import get_promotions

from .forms import BookingForm, ContactForm
from .models import (
    BlogCategory, BlogPost, Booking, Course, ExpertiseCard, FarmSection, GalleryItem,
    Milestone, Product, Service, SiteSetting, Testimonial,
)

signer = Signer(salt="booking")


def home(request):
    if getattr(request, "is_platform_site", False):
        from tenants.views import landing
        return landing(request)
    t = request.tenant
    return render(request, "main/home.html", {
        "services": Service.objects.filter(tenant=t, is_active=True),
        "courses": Course.objects.filter(tenant=t, is_active=True)[:3],
        "posts": BlogPost.objects.filter(tenant=t, is_published=True).select_related("category")[:3],
        "testimonials": Testimonial.objects.filter(tenant=t, is_active=True)[:6],
        "videos": GalleryItem.objects.filter(tenant=t).exclude(youtube_url="")[:3],
        "promo_cards": get_promotions(t, "card", limit=2),
    })


def about(request):
    t = request.tenant
    return render(request, "main/about.html", {
        "education": Milestone.objects.filter(tenant=t, kind="education"),
        "career": Milestone.objects.filter(tenant=t, kind="career"),
        "cards": ExpertiseCard.objects.filter(tenant=t),
        "gallery": GalleryItem.objects.filter(tenant=t)[:12],
    })


def services(request):
    return render(request, "main/services.html", {
        "services": Service.objects.filter(tenant=request.tenant, is_active=True),
    })


def service_detail(request, slug):
    t = request.tenant
    service = get_object_or_404(Service, tenant=t, slug=slug, is_active=True)
    others = Service.objects.filter(tenant=t, is_active=True).exclude(pk=service.pk)[:3]
    return render(request, "main/service_detail.html", {
        "service": service, "others": others, "promo_cards": get_promotions(t, "card"),
    })


def courses(request):
    return render(request, "main/courses.html", {
        "courses": Course.objects.filter(tenant=request.tenant, is_active=True),
    })


def course_detail(request, slug):
    course = get_object_or_404(Course, tenant=request.tenant, slug=slug, is_active=True)
    return render(request, "main/course_detail.html", {"course": course})


def farm(request):
    return render(request, "main/farm.html", {"sections": FarmSection.objects.filter(tenant=request.tenant)})


def products(request):
    return render(request, "main/products.html", {
        "products": Product.objects.filter(tenant=request.tenant, is_active=True),
    })


def blog(request):
    t = request.tenant
    posts = BlogPost.objects.filter(tenant=t, is_published=True).select_related("category")
    category = request.GET.get("c")
    if category:
        posts = posts.filter(category__slug=category)
    page = Paginator(posts, 9).get_page(request.GET.get("page"))
    return render(request, "main/blog.html", {
        "page": page, "categories": BlogCategory.objects.filter(tenant=t), "active_category": category,
    })


def blog_detail(request, slug):
    t = request.tenant
    post = get_object_or_404(BlogPost, tenant=t, slug=slug, is_published=True)
    related = BlogPost.objects.filter(tenant=t, is_published=True, category=post.category).exclude(pk=post.pk)[:3]
    return render(request, "main/blog_detail.html", {
        "post": post, "related": related, "promo_cards": get_promotions(t, "card"),
    })


def booking(request):
    t = request.tenant
    initial = {}
    if slug := request.GET.get("service"):
        initial["service"] = Service.objects.filter(tenant=t, slug=slug).first()
    if slug := request.GET.get("course"):
        initial["course"] = Course.objects.filter(tenant=t, slug=slug).first()

    form = BookingForm(request.POST or None, initial=initial, tenant=t)
    if request.method == "POST" and form.is_valid():
        b = form.save()
        return redirect("booking_success", token=signer.sign(b.pk))
    prices = {
        "services": {str(s.pk): {"name": s.title, "price": s.fee} for s in form.fields["service"].queryset},
        "courses": {str(c.pk): {"name": c.title, "price": c.final_price} for c in form.fields["course"].queryset},
    }
    return render(request, "main/booking.html", {"form": form, "prices": prices})


def booking_success(request, token):
    try:
        pk = int(signer.unsign(token))
    except (BadSignature, ValueError):
        raise Http404
    b = get_object_or_404(Booking, pk=pk, tenant=request.tenant)
    site = SiteSetting.for_tenant(request.tenant)
    return render(request, "main/booking_success.html", {
        "b": b, "wa_payment_url": site.whatsapp_link(b.whatsapp_message()),
    })


def contact(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        msg = form.save(commit=False)
        msg.tenant = request.tenant
        msg.save()
        messages.success(request, "আপনার বার্তা পাঠানো হয়েছে। শীঘ্রই যোগাযোগ করা হবে।")
        return redirect("contact")
    return render(request, "main/contact.html", {"form": form})


def promo_click(request, pk):
    """Count a click on a sponsored promotion, then send the visitor to the advertiser's link."""
    promo = get_object_or_404(Promotion, pk=pk)
    Promotion.objects.filter(pk=pk).update(clicks=F("clicks") + 1)
    PromotionClick.objects.create(promotion=promo, tenant=getattr(request, "tenant", None))
    return redirect(promo.url)
