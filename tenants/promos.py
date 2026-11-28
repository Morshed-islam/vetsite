from django.db.models import F, Q
from django.utils import timezone

from .models import Promotion


def get_promotions(tenant, placement, limit=1, count_view=True):
    if tenant is None:
        return []
    if placement != "dashboard" and not tenant.show_promotions:
        return []
    today = timezone.localdate()
    qs = (
        Promotion.objects.filter(is_active=True, placement=placement)
        .filter(Q(starts_at__isnull=True) | Q(starts_at__lte=today))
        .filter(Q(ends_at__isnull=True) | Q(ends_at__gte=today))
        .filter(Q(target_all=True) | Q(tenants=tenant))
        .distinct()
        .order_by("-priority", "?")[:limit]
    )
    promos = list(qs)
    if promos and count_view:
        Promotion.objects.filter(pk__in=[p.pk for p in promos]).update(impressions=F("impressions") + 1)
    return promos
