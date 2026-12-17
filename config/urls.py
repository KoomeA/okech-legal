from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from core.urls import page_urlpatterns

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("core.urls")),
    path("", include("firm.urls")),
    path("", include("insights.urls")),
    path("", include("leads.urls")),
    # Must stay last: matches any single-segment path such as /privacy/.
    path("", include((page_urlpatterns, "pages"))),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
