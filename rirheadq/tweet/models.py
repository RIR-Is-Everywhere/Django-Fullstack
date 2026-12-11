from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models
from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse

User = get_user_model()


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    display_name = models.CharField(max_length=80, blank=True)
    profile_picture = models.ImageField(
        upload_to="profiles/", blank=True, null=True
    )

    def __str__(self):
        return self.display_name or self.user.username

    @property
    def resolved_name(self):
        return self.display_name or self.user.username


class Tweet(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tweets")
    text = models.TextField(max_length=280)
    photo = models.ImageField(upload_to="photos/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user.username}: {self.text[:30]}"


class ChatThread(models.Model):
    user_one = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="chat_threads_started"
    )
    user_two = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="chat_threads_received"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.CheckConstraint(
                check=~Q(user_one=models.F("user_two")),
                name="chat_thread_distinct_users",
            ),
            models.UniqueConstraint(
                fields=["user_one", "user_two"],
                name="unique_chat_thread_pair",
            ),
        ]

    def clean(self):
        if self.user_one_id == self.user_two_id:
            raise ValidationError("A chat thread needs two different users.")

    def save(self, *args, **kwargs):
        if self.user_one_id and self.user_two_id and self.user_one_id > self.user_two_id:
            self.user_one_id, self.user_two_id = self.user_two_id, self.user_one_id
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user_one.username} <> {self.user_two.username}"

    @classmethod
    def get_or_create_between(cls, first_user, second_user):
        low_user, high_user = sorted([first_user, second_user], key=lambda user: user.pk)
        thread, _ = cls.objects.get_or_create(user_one=low_user, user_two=high_user)
        return thread

    def other_user(self, current_user):
        return self.user_two if current_user == self.user_one else self.user_one

    def absolute_url_for(self, current_user):
        return reverse("chat_detail", args=[self.other_user(current_user).username])


class ChatMessage(models.Model):
    thread = models.ForeignKey(
        ChatThread, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="sent_messages"
    )
    body = models.TextField(max_length=1000, blank=True)
    image = models.ImageField(upload_to="chat/images/", blank=True, null=True)
    video = models.FileField(
        upload_to="chat/videos/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["mp4", "mov", "webm", "mkv"])],
    )
    voice = models.FileField(
        upload_to="chat/voice/",
        blank=True,
        null=True,
        validators=[FileExtensionValidator(["mp3", "wav", "ogg", "m4a"])],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    seen_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender.username}: {self.body[:30]}"

    def clean(self):
        super().clean()
        if not any([self.body, self.image, self.video, self.voice]):
            raise ValidationError("Add a message or an attachment before sending.")

    def save(self, *args, **kwargs):
        self.full_clean()
        result = super().save(*args, **kwargs)
        ChatThread.objects.filter(pk=self.thread_id).update(updated_at=self.created_at)
        return result

    @property
    def has_media(self):
        return any([self.image, self.video, self.voice])

    def preview_text(self):
        if self.body:
            # Truncate to 50 chars with ellipsis
            text = self.body
            if len(text) > 50:
                text = text[:50] + "..."
            return text
        if self.image:
            return "Sent a picture"
        if self.video:
            return "Sent a video"
        if self.voice:
            return "Sent a voice message"
        return "Started a conversation"


@receiver(post_save, sender=User)
def ensure_profile_exists(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)
