from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("feed/", views.dashboard, name="dashboard"),
    path("profile/", views.my_profile, name="my_profile"),
    path("users/<str:username>/", views.profile_detail, name="profile_detail"),
    path("posts/create/", views.tweet_create, name="tweet_create"),
    path("posts/<int:tweet_id>/edit/", views.tweet_edit, name="tweet_edit"),
    path("posts/<int:tweet_id>/delete/", views.tweet_delete, name="tweet_delete"),
    path("messages/", views.inbox, name="inbox"),
    path("messages/<str:username>/", views.chat_detail, name="chat_detail"),
    path(
        "messages/<str:username>/partial/",
        views.chat_messages_partial,
        name="chat_messages_partial",
    ),
    path("messages/<str:username>/start/", views.start_chat, name="start_chat"),
]
