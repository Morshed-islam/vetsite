from django.urls import path

from . import platform_views as pv
from . import views

app_name = "dashboard"

urlpatterns = [
    path("login/", views.LoginView.as_view(), name="login"),
    path("logout/", views.LogoutView.as_view(), name="logout"),
    path("", views.home, name="home"),
    path("bookings/", views.bookings, name="bookings"),
    path("bookings/<int:pk>/", views.booking_detail, name="booking_detail"),
    path("bookings/<int:pk>/status/", views.booking_status, name="booking_status"),
    path("bookings/<int:pk>/delete/", views.booking_delete, name="booking_delete"),
    path("messages/", views.inbox, name="inbox"),
    path("messages/<int:pk>/action/", views.inbox_action, name="inbox_action"),
    path("settings/", views.site_settings, name="settings"),
    path("appearance/", views.appearance, name="appearance"),
    path("c/<slug:key>/", views.section_list, name="section_list"),
    path("c/<slug:key>/add/", views.section_edit, name="section_add"),
    path("c/<slug:key>/<int:pk>/", views.section_edit, name="section_edit"),
    path("c/<slug:key>/<int:pk>/delete/", views.section_delete, name="section_delete"),
    path("c/<slug:key>/<int:pk>/toggle/<str:field>/", views.section_toggle, name="section_toggle"),
    # super admin
    path("platform/", pv.platform_home, name="platform_home"),
    path("platform/doctors/", pv.platform_tenants, name="platform_tenants"),
    path("platform/doctors/add/", pv.platform_tenant_add, name="platform_tenant_add"),
    path("platform/doctors/<int:pk>/", pv.platform_tenant_edit, name="platform_tenant_edit"),
    path("platform/switch/", pv.platform_switch, name="platform_switch"),
    path("platform/settings/", pv.platform_settings, name="platform_settings"),
]
