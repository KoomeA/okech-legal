from django.urls import path

from . import views

app_name = "firm"

urlpatterns = [
    path("practice-areas/<slug:slug>/", views.practice_area_detail, name="practice_area"),
    path("sectors/<slug:slug>/", views.sector_detail, name="sector"),
    path("team/<slug:slug>/", views.team_member_detail, name="team_member"),
]
