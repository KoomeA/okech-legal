from django.urls import path

from . import views

app_name = "leads"

urlpatterns = [
    path("contact/", views.contact, name="contact"),
    path("contact/thank-you/", views.contact_thanks, name="contact_thanks"),
    path("firm-profile/", views.firm_profile, name="firm_profile"),
    path("firm-profile/download/<str:token>/", views.firm_profile_file, name="firm_profile_file"),
    path("newsletter/", views.newsletter, name="newsletter"),
    path("newsletter/check-your-inbox/", views.newsletter_sent, name="newsletter_sent"),
    path("newsletter/confirm/<str:token>/", views.newsletter_confirm, name="newsletter_confirm"),
    path("newsletter/unsubscribe/<str:token>/", views.newsletter_unsubscribe, name="newsletter_unsubscribe"),
]
