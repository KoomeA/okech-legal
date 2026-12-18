from django.urls import path

from . import feeds, views

app_name = "insights"

urlpatterns = [
    path("insights/", views.index, name="index"),
    path("insights/feed/", feeds.LatestInsightsFeed(), name="feed"),
    path("insights/feed/atom/", feeds.LatestInsightsAtomFeed(), name="feed_atom"),
    path("insights/topic/<slug:slug>/", views.topic, name="topic"),
    path("insights/author/<slug:slug>/", views.author, name="author"),
    path("insights/preview/<str:token>/", views.preview, name="preview"),
    path("insights/<slug:slug>/", views.detail, name="detail"),
]
