from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("services/", views.services, name="services"),
    path("services/<str:slug>/", views.service_detail, name="service_detail"),
    path("courses/", views.courses, name="courses"),
    path("courses/<str:slug>/", views.course_detail, name="course_detail"),
    path("farm/", views.farm, name="farm"),
    path("products/", views.products, name="products"),
    path("blog/", views.blog, name="blog"),
    path("blog/<str:slug>/", views.blog_detail, name="blog_detail"),
    path("booking/", views.booking, name="booking"),
    path("booking/done/<str:token>/", views.booking_success, name="booking_success"),
    path("contact/", views.contact, name="contact"),
    path("go/<int:pk>/", views.promo_click, name="promo_click"),
]
