from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.forms import modelform_factory

from main.models import Booking, SiteSetting
from tenants.models import PlatformSetting, Tenant


def style_form(form):
    for name, field in form.fields.items():
        w = field.widget
        if isinstance(w, forms.CheckboxInput):
            w.attrs["class"] = "switch-input"
        elif isinstance(w, forms.ClearableFileInput):
            w.attrs["class"] = "file-input"
            w.attrs.setdefault("accept", "image/*")
        elif isinstance(w, forms.Textarea):
            w.attrs.update({"class": "d-input", "rows": 6 if name in ("content", "body", "description") else 3})
        elif isinstance(w, forms.SelectMultiple):
            w.attrs.update({"class": "d-input", "size": 6})
        elif isinstance(w, forms.DateInput):
            w.input_type = "date"
            w.format = "%Y-%m-%d"
            w.attrs["class"] = "d-input"
        else:
            w.attrs["class"] = "d-input"
    return form


def form_for(model, fields, tenant=None):
    base = modelform_factory(model, fields=fields)

    class StyledForm(base):
        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            # Only offer this doctor's own related objects (e.g. their blog categories).
            for f in self.fields.values():
                qs = getattr(f, "queryset", None)
                if tenant is not None and qs is not None and hasattr(qs.model, "tenant_id"):
                    f.queryset = qs.filter(tenant=tenant)
            style_form(self)

        def clean_slug(self):
            slug = self.cleaned_data.get("slug")
            if slug and tenant is not None:
                dup = model.objects.filter(tenant=tenant, slug=slug).exclude(pk=self.instance.pk)
                if dup.exists():
                    raise forms.ValidationError("এই URL আগে থেকেই ব্যবহৃত হচ্ছে — অন্য একটি দিন।")
            return slug

    return StyledForm


class SiteSettingForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        exclude = ["tenant"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style_form(self)


class BookingEditForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["status", "amount", "payment_method", "transaction_id", "preferred_date", "mode", "admin_note"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style_form(self)


class LoginForm(AuthenticationForm):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.fields["username"].widget.attrs.update({"class": "d-input", "placeholder": "ইউজারনেম", "autofocus": True})
        self.fields["password"].widget.attrs.update({"class": "d-input", "placeholder": "পাসওয়ার্ড"})
        self.fields["username"].label = "ইউজারনেম"
        self.fields["password"].label = "পাসওয়ার্ড"

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        from .access import can_use_dashboard
        if not can_use_dashboard(user):
            raise forms.ValidationError("এই অ্যাকাউন্টের ড্যাশবোর্ডে প্রবেশের অনুমতি নেই।")


RESERVED_SLUGS = {"www", "admin", "dashboard", "api", "mail", "static", "media", "app"}


class TenantForm(forms.ModelForm):
    class Meta:
        model = Tenant
        fields = ["name", "slug", "domain", "theme", "booking_prefix", "plan", "monthly_fee", "paid_until",
                  "is_active", "show_promotions", "show_developer_credit", "contact_phone", "notes"]

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style_form(self)

    def clean_slug(self):
        import re
        slug = self.cleaned_data["slug"].strip().lower()
        if not re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,58}[a-z0-9])?", slug):
            raise forms.ValidationError("শুধু ইংরেজি ছোট হাতের অক্ষর, সংখ্যা ও হাইফেন (-) ব্যবহার করুন।")
        if slug in RESERVED_SLUGS:
            raise forms.ValidationError("এই নামটি সংরক্ষিত — অন্য একটি দিন।")
        return slug


class DoctorAccountForm(forms.Form):
    username = forms.CharField(label="লগইন ইউজারনেম", max_length=150)
    password = forms.CharField(label="পাসওয়ার্ড", min_length=8, required=False,
                               widget=forms.PasswordInput(render_value=False),
                               help_text="কমপক্ষে ৮ অক্ষর। এডিট করার সময় ফাঁকা রাখলে আগের পাসওয়ার্ডই থাকবে।")

    def __init__(self, *a, user=None, **kw):
        super().__init__(*a, **kw)
        self.user = user
        if user is None:
            self.fields["password"].required = True
            self.fields["password"].help_text = "কমপক্ষে ৮ অক্ষর। ডাক্তারকে এটি জানিয়ে দিন।"
        style_form(self)

    def clean_username(self):
        u = self.cleaned_data["username"].strip()
        qs = User.objects.filter(username__iexact=u)
        if self.user:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise forms.ValidationError("এই ইউজারনেম আগে থেকেই আছে।")
        return u


class PlatformSettingForm(forms.ModelForm):
    class Meta:
        model = PlatformSetting
        fields = "__all__"

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        style_form(self)
