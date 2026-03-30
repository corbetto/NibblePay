from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("add_to_cart", views.add_to_cart, name="add_to_cart"),
    path("remove_from_cart", views.remove_from_cart, name="remove_from_cart"),
    path("card_scanned", views.card_scanned, name="card_scanned"),
    path("finish_cart", views.finish_cart, name="finish_cart"),
    path("export_data", views.export_data, name="export_data"),
    path("export_full_db", views.export_full_db, name="export_full_db"),
    path("add_payment", views.add_payment, name="add_payment"),
]