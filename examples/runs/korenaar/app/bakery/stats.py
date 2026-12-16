"""The numbers of the Vandaag screen. Every query starts from the reader's own bakery: no other
bakery's orders can reach a total (the second-user test in tests.py checks this)."""
import datetime

from django.db.models import Count, Sum
from django.db.models.functions import ExtractHour

from .models import Order, OrderLine

FIRST_HOUR, LAST_HOUR = 6, 17


def orders_of(bakery, day):
    """The orders to pick up on that day, cancelled ones left out."""
    return Order.objects.filter(bakery=bakery, pickup_date=day).exclude(status="geannuleerd")


def tiles(bakery, day):
    today = orders_of(bakery, day)
    count = today.count()
    return {
        "orders": count,
        "orders_last_week": orders_of(bakery, day - datetime.timedelta(days=7)).count(),
        "pieces": OrderLine.objects.filter(order__in=today).aggregate(n=Sum("quantity"))["n"] or 0,
        "open": today.filter(status="open").count(),
    }


def per_hour(bakery, day):
    """Orders per pickup hour, every hour from FIRST_HOUR to LAST_HOUR, zero where none."""
    counts = dict(orders_of(bakery, day).annotate(hour=ExtractHour("pickup_time"))
                  .values_list("hour").annotate(n=Count("id")).values_list("hour", "n"))
    hours = [{"hour": h, "count": counts.get(h, 0)} for h in range(FIRST_HOUR, LAST_HOUR + 1)]
    outside = sum(n for h, n in counts.items() if not FIRST_HOUR <= h <= LAST_HOUR)
    return hours, outside


def to_bake(bakery, day):
    """Per product: how many pieces, and when they come out of the oven; earliest first."""
    return list(OrderLine.objects.filter(order__in=orders_of(bakery, day))
                .values("product__name", "product__ready_at")
                .annotate(pieces=Sum("quantity"))
                .order_by("product__ready_at", "product__name"))
