from django.contrib import admin

from .models import Bakery, Member, Order, OrderLine, Product

admin.site.register([Bakery, Member, Product])


class LineInline(admin.TabularInline):
    model = OrderLine


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [LineInline]
    list_display = ["customer", "pickup_date", "pickup_time", "status"]
