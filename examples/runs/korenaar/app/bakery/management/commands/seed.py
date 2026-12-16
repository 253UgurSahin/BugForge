"""Seed data for development: two bakeries, their people, products and three weeks of orders.

Everything here is made up. Demo password: the DEMO_PASSWORD environment variable, else "korenaar-demo".
"""
import datetime
import os
import random

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from bakery.models import Bakery, Member, Order, OrderLine, Product

PRODUCTS = [  # name, price in cents, ready at, how popular
    ("Croissant", 145, "06:30", 9), ("Volkoren", 395, "06:45", 8), ("Wit casino", 325, "06:45", 6),
    ("Desem", 545, "07:15", 5), ("Spelt", 475, "07:15", 4), ("Krentenbol", 95, "07:30", 6),
    ("Rogge", 425, "08:00", 2), ("Meergranen", 445, "08:00", 3), ("Suikerbrood", 650, "08:30", 2),
]
NAMES = ["Jansen", "De Vries", "Bakker", "Visser", "Smit", "Meijer", "De Boer", "Mulder", "De Groot", "Bos",
         "Vos", "Peters", "Hendriks", "Van Leeuwen", "Dekker", "Brouwer", "De Wit", "Dijkstra", "Smits", "Van Dam"]
HOURS = [6, 7, 7, 7, 8, 8, 8, 9, 9, 10, 10, 11, 12, 12, 13, 14, 15, 16, 16, 17]


class Command(BaseCommand):
    help = "Fill the database with made-up bakeries, people and orders (development only)."

    @transaction.atomic
    def handle(self, *args, **options):
        password = os.environ.get("DEMO_PASSWORD", "korenaar-demo")
        Order.objects.all().delete()  # lines first: a product in an order cannot go
        Bakery.objects.all().delete()
        User.objects.filter(username__in=["bakker", "verkoop", "zuid"]).delete()
        rng = random.Random(7)
        today = timezone.localdate()
        for name, people, size in [("De Korenaar", [("bakker", "bakker"), ("verkoop", "verkoop")], 1.0),
                                   ("Bakkerij Zuid", [("zuid", "bakker")], 0.6)]:
            bakery = Bakery.objects.create(name=name)
            for username, role in people:
                user = User.objects.create_user(username, password=password)
                Member.objects.create(user=user, bakery=bakery, role=role)
            products = [Product.objects.create(bakery=bakery, name=n, price_cents=p, ready_at=t) for n, p, t, _ in PRODUCTS]
            weights = [w for *_, w in PRODUCTS]
            for back in range(21, -2, -1):  # three weeks back to tomorrow
                day = today - datetime.timedelta(days=back)
                count = int((46 if back == 0 else rng.randint(30, 48)) * size)
                for i in range(count):
                    order = Order.objects.create(
                        bakery=bakery, customer=rng.choice(NAMES), pickup_date=day,
                        pickup_time=datetime.time(rng.choice(HOURS), rng.choice([0, 15, 30, 45])),
                        status="afgehaald" if back > 0 else ("geannuleerd" if i % 23 == 5 else "open"))
                    for product in {p.pk: p for p in rng.sample(products, k=rng.randint(1, 3), counts=weights)}.values():
                        OrderLine.objects.create(order=order, product=product, quantity=rng.randint(1, 6),
                                                 price_cents=product.price_cents)
        self.stdout.write("Seeded De Korenaar and Bakkerij Zuid (users: bakker, verkoop, zuid).")
