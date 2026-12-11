from django.db.models import Q

from .models import ChatMessage, ChatThread


def unread_message_count(request):
    if not request.user.is_authenticated:
        return {"unread_message_count": 0}

    thread_ids = ChatThread.objects.filter(
        Q(user_one=request.user) | Q(user_two=request.user)
    ).values_list("id", flat=True)
    unread_count = ChatMessage.objects.filter(
        thread_id__in=thread_ids, seen_at__isnull=True
    ).exclude(sender=request.user).count()
    return {"unread_message_count": unread_count}
