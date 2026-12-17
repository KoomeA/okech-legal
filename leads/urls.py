from django.urls import path

from . import views

app_name = "leads"

urlpatterns = [
    path("contact/", views.contact, name="contact"),
    path("contact/thank-you/", views.contact_thanks, name="contact_thanks"),
    path("firm-profile/", views.firm_profile, name="firm_profile"),
    path("firm-profile/download/<str:token>/", views.firm_profile_file, name="firm_profile_file"),
]
