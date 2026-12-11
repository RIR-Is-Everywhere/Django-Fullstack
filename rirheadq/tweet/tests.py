from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .models import ChatMessage, ChatThread, Profile, Tweet


class SocialAppTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            username="alice", email="alice@example.com", password="testpass123"
        )
        self.bob = User.objects.create_user(
            username="bob", email="bob@example.com", password="testpass123"
        )
        self.alice.profile.display_name = "Alice Ray"
        self.alice.profile.save()

    def test_dashboard_redirects_for_anonymous_users(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_logged_in_user_can_create_post(self):
        self.client.login(username="alice", password="testpass123")
        response = self.client.post(
            reverse("tweet_create"),
            {"text": "Shipping the first message board update."},
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(
            Tweet.objects.filter(
                user=self.alice, text="Shipping the first message board update."
            ).exists()
        )

    def test_dashboard_search_matches_display_name_and_email(self):
        Tweet.objects.create(
            user=self.alice,
            text="Portfolio project launch post",
        )
        self.client.login(username="bob", password="testpass123")
        by_display_name = self.client.get(reverse("dashboard"), {"q": "Alice Ray"})
        self.assertContains(by_display_name, "Portfolio project launch post")

        by_email = self.client.get(reverse("dashboard"), {"q": "alice@example.com"})
        self.assertContains(by_email, "Portfolio project launch post")

    def test_my_profile_redirects_to_profile_detail(self):
        self.client.login(username="alice", password="testpass123")
        response = self.client.get(reverse("my_profile"))
        self.assertRedirects(response, reverse("profile_detail", args=["alice"]))

    def test_profile_detail_shows_users_uploaded_posts(self):
        Tweet.objects.create(
            user=self.alice,
            text="My uploaded project update",
        )
        self.client.login(username="bob", password="testpass123")
        response = self.client.get(reverse("profile_detail", args=["alice"]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Alice Ray")
        self.assertContains(response, "My uploaded project update")

    def test_own_profile_allows_profile_picture_upload(self):
        image_file = SimpleUploadedFile(
            "avatar.gif",
            (
                b"GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00"
                b"\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00,"
                b"\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;"
            ),
            content_type="image/gif",
        )
        self.client.login(username="alice", password="testpass123")
        response = self.client.post(
            reverse("profile_detail", args=["alice"]),
            {"profile_picture": image_file},
        )
        self.assertRedirects(response, reverse("profile_detail", args=["alice"]))
        self.alice.profile.refresh_from_db()
        self.assertTrue(bool(self.alice.profile.profile_picture))

    def test_chat_detail_creates_thread_and_message(self):
        self.client.login(username="alice", password="testpass123")
        response = self.client.post(
            reverse("chat_detail", args=[self.bob.username]),
            {"body": "Hey Bob, welcome to the platform."},
        )
        self.assertRedirects(response, reverse("chat_detail", args=[self.bob.username]))
        thread = ChatThread.objects.get()
        self.assertEqual(thread.other_user(self.alice), self.bob)
        self.assertTrue(
            ChatMessage.objects.filter(
                thread=thread, sender=self.alice, body="Hey Bob, welcome to the platform."
            ).exists()
        )

    def test_chat_detail_accepts_voice_attachment(self):
        self.client.login(username="alice", password="testpass123")
        voice_file = SimpleUploadedFile(
            "note.ogg", b"fake-audio-content", content_type="audio/ogg"
        )
        response = self.client.post(
            reverse("chat_detail", args=[self.bob.username]),
            {"body": "", "voice": voice_file},
        )
        self.assertRedirects(response, reverse("chat_detail", args=[self.bob.username]))
        self.assertTrue(ChatMessage.objects.filter(sender=self.alice).exclude(voice="").exists())

    def test_opening_chat_marks_other_users_messages_seen(self):
        thread = ChatThread.get_or_create_between(self.alice, self.bob)
        ChatMessage.objects.create(
            thread=thread,
            sender=self.alice,
            body="Check this when you log in.",
        )
        self.client.login(username="bob", password="testpass123")
        response = self.client.get(reverse("chat_detail", args=[self.alice.username]))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(ChatMessage.objects.get(thread=thread).seen_at)

    def test_layout_shows_unread_message_count(self):
        thread = ChatThread.get_or_create_between(self.alice, self.bob)
        ChatMessage.objects.create(
            thread=thread,
            sender=self.alice,
            body="Unread message one",
        )
        ChatMessage.objects.create(
            thread=thread,
            sender=self.alice,
            body="Unread message two",
        )
        self.client.login(username="bob", password="testpass123")
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'class="nav-badge">2<', html=False)

    def test_register_logs_in_new_user(self):
        response = self.client.post(
            reverse("register"),
            {
                "display_name": "Charlie Stone",
                "username": "charlie",
                "email": "charlie@example.com",
                "password1": "safePassword123",
                "password2": "safePassword123",
            },
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(User.objects.filter(username="charlie").exists())
        self.assertEqual(
            Profile.objects.get(user__username="charlie").display_name, "Charlie Stone"
        )
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)

    def test_register_rejects_duplicate_email(self):
        response = self.client.post(
            reverse("register"),
            {
                "display_name": "Another Alice",
                "username": "alice-two",
                "email": "ALICE@example.com",
                "password1": "safePassword123",
                "password2": "safePassword123",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This email is already registered.")
        self.assertFalse(User.objects.filter(username="alice-two").exists())

    def test_user_profile_is_created_automatically(self):
        user = User.objects.create_user(
            username="dana", email="dana@example.com", password="testpass123"
        )
        self.assertTrue(Profile.objects.filter(user=user).exists())
