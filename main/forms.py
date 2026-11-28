import re

from django import forms

from .models import Booking, ContactMessage, Course, Service


def clean_bd_phone(value):
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("88"):
        digits = digits[2:]
    if not re.fullmatch(r"01[3-9]\d{8}", digits):
        raise forms.ValidationError("সঠিক মোবাইল নম্বর দিন (যেমন 017XXXXXXXX)।")
    return digits


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = [
            "name", "phone", "district", "service", "course", "mode",
            "preferred_date", "animal_info", "message", "payment_method", "transaction_id",
        ]
        widgets = {
            "preferred_date": forms.DateInput(attrs={"type": "date"}),
            "payment_method": forms.RadioSelect,
            "message": forms.Textarea(attrs={"rows": 3, "placeholder": "পশুর সমস্যা বা আপনার প্রশ্ন লিখুন"}),
            "name": forms.TextInput(attrs={"placeholder": "আপনার পূর্ণ নাম"}),
            "phone": forms.TextInput(attrs={"placeholder": "01XXXXXXXXX", "inputmode": "tel"}),
            "district": forms.TextInput(attrs={"placeholder": "যেমন: দিনাজপুর"}),
            "animal_info": forms.TextInput(attrs={"placeholder": "যেমন: গাভী ৩টি, ষাঁড় ২টি"}),
            "transaction_id": forms.TextInput(attrs={"placeholder": "পেমেন্ট করে থাকলে দিন (ঐচ্ছিক)"}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        self.fields["service"].queryset = Service.objects.filter(tenant=tenant, is_active=True, bookable=True)
        self.fields["service"].empty_label = "— সেবা বাছাই করুন —"
        self.fields["course"].queryset = Course.objects.filter(tenant=tenant, is_active=True, enrollment_open=True)
        self.fields["course"].empty_label = "— কোর্স নয় —"
        for name, f in self.fields.items():
            if name != "payment_method":
                f.widget.attrs.setdefault("class", "input")

    def clean_phone(self):
        return clean_bd_phone(self.cleaned_data.get("phone"))

    def clean(self):
        data = super().clean()
        if not data.get("service") and not data.get("course"):
            raise forms.ValidationError("একটি সেবা অথবা কোর্স বাছাই করুন।")
        return data

    def save(self, commit=True):
        booking = super().save(commit=False)
        booking.tenant = self.tenant
        # Amount is computed server-side so it can't be tampered with in the browser.
        if booking.course:
            booking.amount = booking.course.final_price
        elif booking.service:
            booking.amount = booking.service.fee
        if commit:
            booking.save()
        return booking


class ContactForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["name", "phone", "subject", "message"]
        widgets = {
            "message": forms.Textarea(attrs={"rows": 4}),
            "phone": forms.TextInput(attrs={"inputmode": "tel"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs.setdefault("class", "input")

    def clean_phone(self):
        return clean_bd_phone(self.cleaned_data.get("phone"))
