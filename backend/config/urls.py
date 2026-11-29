from django.contrib import admin
from django.urls import path
from tracker import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.index, name="index"),
    path("api/login/", views.api_login, name="api_login"),
    path("api/entries/", views.api_entries, name="api_entries"),
    path("api/entries/<int:entry_id>/", views.api_entry_detail, name="api_entry_detail"),
    path("api/stats/", views.api_stats, name="api_stats"),
    path("api/import/", views.api_import, name="api_import"),

]
