from django.conf import settings
from django.db import models


class Bakery(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name


class Member(models.Model):
    """A person who works at one bakery: the baker or someone in the shop."""

    ROLES = [("bakker", "Bakker"), ("verkoop", "Verkoop")]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="member")
    bakery = models.ForeignKey(Bakery, on_delete=models.CASCADE, related_name="members")
    role = models.CharField(max_length=10, choices=ROLES)


class Product(models.Model):
    bakery = models.ForeignKey(Bakery, on_delete=models.CASCADE, related_name="products")
    name = models.CharField(max_length=100)
    price_cents = models.PositiveIntegerField()
    ready_at = models.TimeField(help_text="when it comes out of the oven")

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUSES = [("open", "Open"), ("afgehaald", "Afgehaald"), ("geannuleerd", "Geannuleerd")]
    bakery = models.ForeignKey(Bakery, on_delete=models.CASCADE, related_name="orders")
    customer = models.CharField(max_length=100)
    pickup_date = models.DateField()
    pickup_time = models.TimeField()
    status = models.CharField(max_length=12, choices=STATUSES, default="open")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pickup_date", "pickup_time"]

    @property
    def total_cents(self):
        return sum(line.quantity * line.price_cents for line in self.lines.all())


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    price_cents = models.PositiveIntegerField()
