from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from tweet.forms import StyledAuthenticationForm
from tweet import views as tweet_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("tweet.urls")),
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(authentication_form=StyledAuthenticationForm),
        name="login",
    ),
    path("accounts/", include("django.contrib.auth.urls")),
    path("accounts/register/", tweet_views.register, name="register"),
    path("health/", tweet_views.health_check, name="health_check"),
    path("csp-report/", tweet_views.csp_report, name="csp_report"),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
