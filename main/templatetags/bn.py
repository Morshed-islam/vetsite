from django import template

register = template.Library()
_BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")


@register.filter
def bn(value):
    """Convert ASCII digits to Bangla digits (adds thousands separators to ints)."""
    if isinstance(value, int):
        value = f"{value:,}"
    return str(value).translate(_BN)


@register.filter
def taka(value):
    if not value:
        return "আলোচনা সাপেক্ষে"
    return "৳" + bn(int(value))


@register.filter
def initials(value):
    parts = [p for p in str(value).split() if p]
    return "".join(p[0] for p in parts[:2]).upper()
