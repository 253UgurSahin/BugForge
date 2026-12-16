import datetime
import logging

from django.contrib.auth.decorators import login_required
from django.db import DatabaseError
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.formats import date_format

from . import stats
from .models import Order

logger = logging.getLogger(__name__)


def bakery_of(request):
    return request.user.member.bakery


@login_required
def orders(request):
    day = timezone.localdate()
    try:
        day = datetime.date.fromisoformat(request.GET.get("dag", ""))
    except ValueError:
        pass
    rows = Order.objects.filter(bakery=bakery_of(request), pickup_date=day).prefetch_related("lines__product")
    return render(request, "bakery/orders.html", {"orders": rows, "day": day})


@login_required
def order(request, pk):
    row = get_object_or_404(Order, pk=pk, bakery=bakery_of(request))
    return render(request, "bakery/order.html", {"order": row})


def panel(load, *args):
    """One panel's numbers, or None when its query fails: the other panels still show."""
    try:
        return load(*args)
    except DatabaseError:
        logger.exception("Vandaag: a panel could not load")
        return None


def compared(now, before, weekday):
    """Today's orders against the same weekday last week, in words: no up or down arrow, as more
    orders are more work for the baker and good news for the shop."""
    if not before:
        return "vorige %s: geen bestellingen" % weekday
    if now == before:
        return "evenveel als vorige %s" % weekday
    return "%d %s dan vorige %s (%d)" % (abs(now - before), "meer" if now > before else "minder", weekday, before)


@login_required
def today(request):
    bakery, day = bakery_of(request), timezone.localdate()
    hours = panel(stats.per_hour, bakery, day)
    if hours:
        hours, outside = hours
        top = max(h["count"] for h in hours) or 1
        scale = next(s for s in (2, 4, 5, 10, 20, 25, 50, 100, 200, 500, 1000, 10**9) if s >= top)
        for slot, h in enumerate(hours):  # the SVG is 10 units per hour and 100 high; a bar is 6 wide
            h["height"] = round(h["count"] / scale * 100, 2)
            h["x"], h["y"] = slot * 10 + 2, round(100 - h["height"], 2)
        busiest = max(hours, key=lambda h: h["count"])
        quiet = min(hours, key=lambda h: h["count"])
        hours = {"rows": hours, "scale": scale, "outside": outside, "busiest": busiest if busiest["count"] else None, "width": len(hours) * 10,
                 "total": sum(h["count"] for h in hours),
                 "desc": "%d uren, van %d:00 tot %d:00. Drukst om %d:00 met %d, rustigst om %d:00 met %d." % (
                     len(hours), hours[0]["hour"], hours[-1]["hour"], busiest["hour"], busiest["count"],
                     quiet["hour"], quiet["count"])}
    tiles = panel(stats.tiles, bakery, day)
    if tiles:
        tiles["compare"] = compared(tiles["orders"], tiles["orders_last_week"], date_format(day, "l"))
    return render(request, "bakery/today.html", {
        "day": day, "now": timezone.localtime(),
        "tiles": tiles,
        "hours": hours,
        "bake": panel(stats.to_bake, bakery, day),
    })
