from django.contrib import admin

from .models import ChatMessage, ChatThread, Profile, Tweet


@admin.register(Tweet)
class TweetAdmin(admin.ModelAdmin):
    list_display = ("user", "text", "created_at")
    search_fields = ("user__username", "text")
    list_filter = ("created_at",)


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("sender", "body", "created_at")


@admin.register(ChatThread)
class ChatThreadAdmin(admin.ModelAdmin):
    list_display = ("user_one", "user_two", "updated_at")
    search_fields = ("user_one__username", "user_two__username")
    inlines = [ChatMessageInline]


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "display_name")
    search_fields = ("user__username", "display_name")
