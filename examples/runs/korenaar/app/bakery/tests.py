import datetime
from unittest import mock

from django.contrib.auth.models import User
from django.db import DatabaseError
from django.test import TestCase
from django.utils import timezone

from .models import Bakery, Member, Order, OrderLine, Product


class OrderScreens(TestCase):
    def setUp(self):
        self.mine, self.other = Bakery.objects.create(name="A"), Bakery.objects.create(name="B")
        for name, bakery in [("a", self.mine), ("b", self.other)]:
            Member.objects.create(user=User.objects.create_user(name, password="pw-test-123"), bakery=bakery, role="bakker")
        bread = Product.objects.create(bakery=self.other, name="Brood", price_cents=300, ready_at=datetime.time(7))
        self.theirs = Order.objects.create(bakery=self.other, customer="Klant-van-bakkerij-B", pickup_date=timezone.localdate(),
                                           pickup_time=datetime.time(9))
        OrderLine.objects.create(order=self.theirs, product=bread, quantity=2, price_cents=300)

    def test_signed_out_goes_to_login(self):
        self.assertEqual(self.client.get("/").status_code, 302)

    def test_another_bakery_is_not_listed_or_opened(self):
        self.client.login(username="a", password="pw-test-123")
        self.assertNotContains(self.client.get("/"), "Klant-van-bakkerij-B")
        self.assertEqual(self.client.get("/bestelling/%d/" % self.theirs.pk).status_code, 404)


class TodayScreen(TestCase):
    """The Vandaag dashboard: its numbers, and that another bakery never sees them."""

    def setUp(self):
        self.today = timezone.localdate()
        self.mine, self.other = Bakery.objects.create(name="Mine"), Bakery.objects.create(name="Other")
        for name, bakery, role in [("baker", self.mine, "bakker"), ("shop", self.mine, "verkoop"), ("rival", self.other, "bakker")]:
            Member.objects.create(user=User.objects.create_user(name, password="pw-test-123"), bakery=bakery, role=role)
        self.bread = Product.objects.create(bakery=self.mine, name="Desem", price_cents=545, ready_at=datetime.time(7, 15))
        rye = Product.objects.create(bakery=self.other, name="Rogge-van-de-ander", price_cents=425, ready_at=datetime.time(8))
        self.order(self.mine, self.bread, 3, datetime.time(8, 15))
        self.order(self.mine, self.bread, 2, datetime.time(8, 45), status="afgehaald")
        self.order(self.mine, self.bread, 9, datetime.time(9), status="geannuleerd")
        self.order(self.mine, self.bread, 1, datetime.time(10), day=self.today - datetime.timedelta(days=7))
        for _ in range(4):
            self.order(self.other, rye, 50, datetime.time(8))

    def order(self, bakery, product, quantity, at, status="open", day=None):
        row = Order.objects.create(bakery=bakery, customer="K", pickup_date=day or self.today, pickup_time=at, status=status)
        OrderLine.objects.create(order=row, product=product, quantity=quantity, price_cents=product.price_cents)

    def test_the_numbers_count_only_the_readers_bakery(self):
        from . import stats
        self.assertEqual(stats.tiles(self.mine, self.today), {"orders": 2, "orders_last_week": 1, "pieces": 5, "open": 1})
        hours, outside = stats.per_hour(self.mine, self.today)
        self.assertEqual({h["hour"]: h["count"] for h in hours if h["count"]}, {8: 2})
        self.assertEqual(outside, 0)
        self.assertEqual([(r["product__name"], r["pieces"]) for r in stats.to_bake(self.mine, self.today)], [("Desem", 5)])

    def test_baker_and_shop_see_their_own_totals_only(self):
        for user in ("baker", "shop"):
            self.client.login(username=user, password="pw-test-123")
            page = self.client.get("/vandaag/")
            self.assertEqual(page.status_code, 200)
            self.assertContains(page, "Desem")
            self.assertNotContains(page, "Rogge-van-de-ander")
            self.assertEqual(page.context["tiles"]["pieces"], 5)

    def test_another_bakery_gets_its_own_totals(self):
        self.client.login(username="rival", password="pw-test-123")
        page = self.client.get("/vandaag/")
        self.assertNotContains(page, "Desem")
        numbers = {k: page.context["tiles"][k] for k in ("orders", "orders_last_week", "pieces", "open")}
        self.assertEqual(numbers, {"orders": 4, "orders_last_week": 0, "pieces": 200, "open": 4})

    def test_a_bakery_id_in_the_address_changes_nothing(self):
        self.client.login(username="rival", password="pw-test-123")
        page = self.client.get("/vandaag/?bakery=%d" % self.mine.pk)
        self.assertNotContains(page, "Desem")

    def test_signed_out_gets_nothing(self):
        page = self.client.get("/vandaag/")
        self.assertEqual(page.status_code, 302)
        self.assertIn("/login/", page["Location"])

    def test_a_panel_that_fails_says_so_and_the_others_still_show(self):
        self.client.login(username="baker", password="pw-test-123")
        with mock.patch("bakery.stats.per_hour", side_effect=DatabaseError("down")), self.assertLogs("bakery.views", "ERROR"):
            page = self.client.get("/vandaag/")
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Deze grafiek kon niet laden")
        self.assertContains(page, "Desem")
        self.assertEqual(page.context["tiles"]["pieces"], 5)

    def test_a_day_without_orders_explains_itself(self):
        Order.objects.filter(bakery=self.mine).delete()
        self.client.login(username="baker", password="pw-test-123")
        page = self.client.get("/vandaag/")
        self.assertContains(page, "Nog geen bestellingen voor vandaag")
        self.assertContains(page, "Nog niets te bakken")
