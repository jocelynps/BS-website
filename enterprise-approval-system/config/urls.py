"""Root URL configuration."""
from django.contrib import admin
from django.http import HttpResponse
from django.urls import path


def home(request):
    return HttpResponse(
        "<h1>Enterprise Approval System</h1>"
        "<p>Project skeleton is running. Features will be added in later stages.</p>"
    )


urlpatterns = [
    path("", home, name="home"),
    path("admin/", admin.site.urls),
    # App routes are registered here as each app is implemented, e.g.:
    # path("accounts/", include("apps.accounts.urls")),
]
