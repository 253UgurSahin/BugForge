from django.urls import path

from . import views

urlpatterns = [
    path("", views.orders, name="orders"),
    path("vandaag/", views.today, name="today"),
    path("bestelling/<int:pk>/", views.order, name="order"),
]
