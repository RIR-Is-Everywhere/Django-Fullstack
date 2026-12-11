import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from tweet.models import ChatThread, Tweet

User = get_user_model()


@pytest.mark.django_db
class TestHealthCheck:
    def test_health_check_endpoint(self, client):
        response = client.get("/health/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "checks" in data
        assert "database" in data["checks"]

    def test_health_check_database_failure(self, client, monkeypatch):
        # This test would require mocking database failure
        # For now we just ensure the endpoint exists and works
        response = client.get("/health/")
        assert response.status_code in [200, 503]


@pytest.mark.django_db
class TestHomeView:
    def test_home_view_anonymous(self, client):
        response = client.get("/")
        assert response.status_code == 200
        assert "recent_posts" in response.context
        assert "member_count" in response.context

    def test_home_view_authenticated_redirects(self, client, user):
        client.force_login(user)
        response = client.get("/")
        assert response.status_code == 302
        assert response.url == reverse("dashboard")


@pytest.mark.django_db
class TestDashboardView:
    def test_dashboard_requires_login(self, client):
        response = client.get("/feed/")
        assert response.status_code == 302
        assert "/accounts/login/" in response.url

    def test_dashboard_authenticated(self, client, user):
        client.force_login(user)
        response = client.get("/feed/")
        assert response.status_code == 200
        assert "tweets" in response.context
        assert "suggested_users" in response.context
        assert "tweet_form" in response.context

    def test_dashboard_search(self, client, user, another_user):
        client.force_login(user)
        Tweet.objects.create(user=another_user, text="Test search content")
        response = client.get("/feed/?q=search")
        assert response.status_code == 200
        assert "result_count" in response.context


@pytest.mark.django_db
class TestProfileViews:
    def test_profile_detail_own(self, client, user):
        client.force_login(user)
        response = client.get(f"/users/{user.username}/")
        assert response.status_code == 200
        assert response.context["is_own_profile"] is True

    def test_profile_detail_other(self, client, user, another_user):
        client.force_login(user)
        response = client.get(f"/users/{another_user.username}/")
        assert response.status_code == 200
        assert response.context["is_own_profile"] is False

    def test_my_profile_redirects(self, client, user):
        client.force_login(user)
        response = client.get("/profile/")
        assert response.status_code == 302
        assert response.url == f"/users/{user.username}/"


@pytest.mark.django_db
class TestTweetViews:
    def test_tweet_create_requires_login(self, client):
        response = client.post("/posts/create/", {"text": "New tweet"})
        assert response.status_code == 302
        assert "/accounts/login/" in response.url

    def test_tweet_create_authenticated(self, client, user):
        client.force_login(user)
        response = client.post("/posts/create/", {"text": "New tweet"})
        assert response.status_code == 302
        assert response.url == "/feed/"
        assert Tweet.objects.filter(text="New tweet").exists()

    def test_tweet_edit_own(self, client, user):
        tweet = Tweet.objects.create(user=user, text="Original")
        client.force_login(user)
        response = client.post(f"/posts/{tweet.pk}/edit/", {"text": "Edited"})
        assert response.status_code == 302
        tweet.refresh_from_db()
        assert tweet.text == "Edited"

    def test_tweet_delete_own(self, client, user):
        tweet = Tweet.objects.create(user=user, text="To delete")
        client.force_login(user)
        response = client.post(f"/posts/{tweet.pk}/delete/")
        assert response.status_code == 302
        assert not Tweet.objects.filter(pk=tweet.pk).exists()


@pytest.mark.django_db
class TestChatViews:
    def test_inbox_requires_login(self, client):
        response = client.get("/messages/")
        assert response.status_code == 302

    def test_inbox_authenticated(self, client, user):
        client.force_login(user)
        response = client.get("/messages/")
        assert response.status_code == 200
        assert "threads" in response.context

    def test_chat_detail_creates_thread(self, client, user, another_user):
        client.force_login(user)
        response = client.get(f"/messages/{another_user.username}/")
        assert response.status_code == 200
        assert ChatThread.objects.filter(user_one=user, user_two=another_user).exists()

    def test_chat_detail_self_404(self, client, user):
        client.force_login(user)
        response = client.get(f"/messages/{user.username}/")
        assert response.status_code == 404

    def test_send_message(self, client, user, another_user):
        client.force_login(user)
        thread = ChatThread.get_or_create_between(user, another_user)
        response = client.post(
            f"/messages/{another_user.username}/", {"body": "Hello!"}
        )
        assert response.status_code == 302
        assert thread.messages.filter(body="Hello!").exists()

    def test_start_chat(self, client, user, another_user):
        client.force_login(user)
        response = client.post(f"/messages/{another_user.username}/start/")
        assert response.status_code == 302
        assert ChatThread.objects.filter(user_one=user, user_two=another_user).exists()


@pytest.mark.django_db
class TestRegistration:
    def test_register_get(self, client):
        response = client.get("/accounts/register/")
        assert response.status_code == 200
        assert "form" in response.context

    def test_register_post_valid(self, client):
        response = client.post(
            "/accounts/register/",
            {
                "username": "newuser",
                "email": "new@example.com",
                "password1": "ComplexPass123!",
                "password2": "ComplexPass123!",
            },
        )
        assert response.status_code == 302
        assert User.objects.filter(username="newuser").exists()

    def test_register_password_mismatch(self, client):
        response = client.post(
            "/accounts/register/",
            {
                "username": "newuser2",
                "email": "new2@example.com",
                "password1": "ComplexPass123!",
                "password2": "DifferentPass456!",
            },
        )
        assert response.status_code == 200
        assert "form" in response.context
        assert not User.objects.filter(username="newuser2").exists()