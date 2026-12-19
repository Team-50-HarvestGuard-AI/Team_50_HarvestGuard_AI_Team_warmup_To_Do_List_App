from django.urls import path

from . import views

urlpatterns = [
    path("app/", views.dashboard, name="dashboard"),
    path("lists/create/", views.create_list, name="create_list"),
    path("lists/samples/", views.add_samples, name="add_samples"),
    path("lists/<int:pk>/", views.list_detail, name="list_detail"),
    path("lists/<int:pk>/rename/", views.rename_list, name="rename_list"),
    path("lists/<int:pk>/delete/", views.delete_list, name="delete_list"),
    path("lists/<int:pk>/export/", views.export_list, name="export_list"),
    path("lists/<int:pk>/clear-completed/", views.clear_completed, name="clear_completed"),
    path("lists/<int:pk>/reorder/", views.reorder_items, name="reorder_items"),
    path("lists/<int:pk>/items/create/", views.create_item, name="create_item"),
    path("lists/<int:pk>/items/bulk/", views.bulk_create_items, name="bulk_create_items"),
    path("lists/<int:pk>/items/<int:item_pk>/edit/", views.edit_item, name="edit_item"),
    path("lists/<int:pk>/items/<int:item_pk>/toggle/", views.toggle_item, name="toggle_item"),
    path("lists/<int:pk>/items/<int:item_pk>/delete/", views.delete_item, name="delete_item"),
]
