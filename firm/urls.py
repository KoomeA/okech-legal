from django.urls import path

from . import views

app_name = "firm"

urlpatterns = [
    path("practice-areas/", views.practice_area_list, name="practice_areas"),
    path("practice-areas/<slug:slug>/", views.practice_area_detail, name="practice_area"),
    path("sectors/", views.sector_list, name="sectors"),
    path("sectors/<slug:slug>/", views.sector_detail, name="sector"),
    path("team/", views.team_list, name="team"),
    path("team/<slug:slug>/", views.team_member_detail, name="team_member"),
]
