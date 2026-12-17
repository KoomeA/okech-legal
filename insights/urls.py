from django.urls import path

from . import views

app_name = "insights"

urlpatterns = [
    path("insights/preview/<str:token>/", views.preview, name="preview"),
    path("insights/<slug:slug>/", views.detail, name="detail"),
]
