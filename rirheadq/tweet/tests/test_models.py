import pytest
from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.utils import timezone
from datetime import timedelta

from tweet.models import ChatThread, ChatMessage, Profile, Tweet

User = get_user_model()


@pytest.mark.django_db
class TestProfile:
    def test_profile_creation(self, user):
        # The post_save signal on User creates the profile automatically
        assert hasattr(user, "profile")
        profile = user.profile
        assert profile.user == user
        assert profile.display_name == ""

    def test_profile_default_display_name(self, user):
        profile = user.profile
        assert profile.display_name == ""
        assert str(profile) == user.username


@pytest.mark.django_db
class TestTweet:
    def test_tweet_creation(self, user):
        tweet = Tweet.objects.create(user=user, text="Hello world!")
        assert tweet.user == user
        assert tweet.text == "Hello world!"
        assert tweet.created_at is not None

    def test_tweet_str_representation(self, user):
        tweet = Tweet.objects.create(user=user, text="Short tweet")
        # Model __str__ returns "username: first 30 chars of text"
        assert str(tweet) == f"{user.username}: Short tweet"

    def test_tweet_ordering(self, user):
        # Created in sequence - ordering is -created_at so latest first
        Tweet.objects.create(user=user, text="First")
        # Small delay to ensure different timestamps
        import time
        time.sleep(0.01)
        Tweet.objects.create(user=user, text="Second")
        tweets = list(Tweet.objects.all())
        assert tweets[0].text == "Second"  # Latest first
        assert tweets[1].text == "First"


@pytest.mark.django_db
class TestChatThread:
    def test_chat_thread_creation(self, user, another_user):
        thread = ChatThread.objects.create(user_one=user, user_two=another_user)
        assert thread.user_one == user
        assert thread.user_two == another_user

    def test_chat_thread_get_or_create(self, user, another_user):
        thread1 = ChatThread.get_or_create_between(user, another_user)
        thread2 = ChatThread.get_or_create_between(another_user, user)
        assert thread1 == thread2

    def test_chat_thread_peer(self, user, another_user):
        thread = ChatThread.objects.create(user_one=user, user_two=another_user)
        assert thread.other_user(user) == another_user
        assert thread.other_user(another_user) == user


@pytest.mark.django_db
class TestChatMessage:
    def test_message_creation(self, user, another_user):
        thread = ChatThread.objects.create(user_one=user, user_two=another_user)
        message = ChatMessage.objects.create(thread=thread, sender=user, body="Hello!")
        assert message.thread == thread
        assert message.sender == user
        assert message.body == "Hello!"
        assert message.seen_at is None

    def test_message_preview(self, user, another_user):
        thread = ChatThread.objects.create(user_one=user, user_two=another_user)
        message = ChatMessage.objects.create(thread=thread, sender=user, body="Short")
        assert message.preview_text() == "Short"

        long_message = ChatMessage.objects.create(
            thread=thread, sender=user, body="A" * 100
        )
        assert len(long_message.preview_text()) == 53  # 50 chars + "..."

    def test_message_str(self, user, another_user):
        thread = ChatThread.objects.create(user_one=user, user_two=another_user)
        message = ChatMessage.objects.create(thread=thread, sender=user, body="Test message")
        assert str(message) == f"{user.username}: Test message"