from django.contrib.auth import get_user_model, login
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Count, Q
from django.http import Http404, HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST
from django.views.decorators.csrf import csrf_exempt

from .forms import MessageForm, ProfilePictureForm, TweetForm, UserRegistrationForm
from .models import ChatThread, Tweet

User = get_user_model()


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    recent_posts = Tweet.objects.select_related("user", "user__profile")[:6]
    for post in recent_posts:
        post.user_display_name = _display_name(post.user)
    member_count = User.objects.count()
    return render(
        request,
        "index.html",
        {"recent_posts": recent_posts, "member_count": member_count},
    )


@login_required
def dashboard(request):
    search_query = request.GET.get("q", "").strip()
    posts = Tweet.objects.select_related("user", "user__profile")
    if search_query:
        posts = posts.filter(
            Q(text__icontains=search_query)
            | Q(user__username__icontains=search_query)
            | Q(user__email__icontains=search_query)
            | Q(user__profile__display_name__icontains=search_query)
        )
    for post in posts:
        post.user_display_name = _display_name(post.user)
    suggested_users = (
        User.objects.exclude(pk=request.user.pk).select_related("profile")
        .annotate(post_count=Count("tweets"))
        .order_by("-post_count", "username")[:8]
    )
    for profile_user in suggested_users:
        profile_user.display_name_value = _display_name(profile_user)
    return render(
        request,
        "tweet/dashboard.html",
        {
            "tweets": posts,
            "suggested_users": suggested_users,
            "threads": _user_threads(request.user),
            "tweet_form": TweetForm(),
            "current_display_name": _display_name(request.user),
            "search_query": search_query,
            "result_count": posts.count() if search_query else None,
        },
    )


@login_required
def my_profile(request):
    return redirect("profile_detail", username=request.user.username)


@login_required
def profile_detail(request, username):
    profile_user = get_object_or_404(User.objects.select_related("profile"), username=username)
    posts = Tweet.objects.filter(user=profile_user).select_related("user", "user__profile")
    for post in posts:
        post.user_display_name = _display_name(post.user)

    if request.user == profile_user and request.method == "POST":
        picture_form = ProfilePictureForm(
            request.POST, request.FILES, instance=profile_user.profile
        )
        if picture_form.is_valid():
            picture_form.save()
            return redirect("profile_detail", username=profile_user.username)
    else:
        picture_form = ProfilePictureForm(instance=profile_user.profile)

    return render(
        request,
        "tweet/profile_detail.html",
        {
            "profile_user": profile_user,
            "profile_display_name": _display_name(profile_user),
            "profile_posts": posts,
            "is_own_profile": request.user == profile_user,
            "picture_form": picture_form,
        },
    )


@login_required
@require_POST
def tweet_create(request):
    form = TweetForm(request.POST, request.FILES)
    if form.is_valid():
        tweet = form.save(commit=False)
        tweet.user = request.user
        tweet.save()
    return redirect("dashboard")


@login_required
def tweet_edit(request, tweet_id):
    tweet = get_object_or_404(Tweet, pk=tweet_id, user=request.user)
    if request.method == "POST":
        form = TweetForm(request.POST, request.FILES, instance=tweet)
        if form.is_valid():
            form.save()
            return redirect("dashboard")
    else:
        form = TweetForm(instance=tweet)
    return render(request, "tweet/tweet_form.html", {"form": form, "tweet": tweet})


@login_required
def tweet_delete(request, tweet_id):
    tweet = get_object_or_404(Tweet, pk=tweet_id, user=request.user)
    if request.method == "POST":
        tweet.delete()
        return redirect("dashboard")
    return render(request, "tweet/tweet_confirm_delete.html", {"tweet": tweet})


@login_required
def inbox(request):
    suggested_users = (
        User.objects.exclude(pk=request.user.pk)
        .select_related("profile")
        .order_by("username")[:12]
    )
    for profile_user in suggested_users:
        profile_user.display_name_value = _display_name(profile_user)
    return render(
        request,
        "tweet/inbox.html",
        {"threads": _user_threads(request.user), "suggested_users": suggested_users},
    )


@login_required
def chat_detail(request, username):
    other_user = get_object_or_404(User, username=username)
    if other_user == request.user:
        raise Http404("You cannot open a chat with yourself.")

    thread = ChatThread.get_or_create_between(request.user, other_user)
    _mark_thread_seen(thread, request.user)

    if request.method == "POST":
        form = MessageForm(request.POST, request.FILES)
        if form.is_valid():
            message = form.save(commit=False)
            message.thread = thread
            message.sender = request.user
            message.save()
            return redirect("chat_detail", username=other_user.username)
    else:
        form = MessageForm()

    return render(
        request,
        "tweet/chat_detail.html",
        {
            "thread": thread,
            "other_user": other_user,
            "other_user_display_name": _display_name(other_user),
            "threads": _user_threads(request.user),
            "form": form,
        },
    )


@login_required
@require_GET
def chat_messages_partial(request, username):
    other_user = get_object_or_404(User, username=username)
    if other_user == request.user:
        return HttpResponseBadRequest("Invalid conversation.")

    thread = ChatThread.get_or_create_between(request.user, other_user)
    _mark_thread_seen(thread, request.user)
    return render(
        request,
        "tweet/partials/chat_messages.html",
        {"thread": thread, "other_user": other_user},
    )


@login_required
@require_POST
def start_chat(request, username):
    other_user = get_object_or_404(User, username=username)
    if other_user == request.user:
        return redirect("inbox")
    ChatThread.get_or_create_between(request.user, other_user)
    return redirect("chat_detail", username=other_user.username)


def register(request):
    next_url = request.POST.get("next") or request.GET.get("next")

    if request.method == "POST":
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect(next_url or "dashboard")
    else:
        form = UserRegistrationForm()

    return render(
        request,
        "registration/register.html",
        {"form": form, "next": next_url},
    )


def _user_threads(user):
    threads = list(
        ChatThread.objects.filter(Q(user_one=user) | Q(user_two=user))
        .select_related("user_one", "user_two", "user_one__profile", "user_two__profile")
        .prefetch_related("messages__sender")
    )
    for thread in threads:
        thread.peer = thread.other_user(user)
        thread.peer_display_name = _display_name(thread.peer)
        thread.latest_message = thread.messages.last()
        thread.latest_preview = (
            thread.latest_message.preview_text() if thread.latest_message else None
        )
    return threads


def _mark_thread_seen(thread, current_user):
    thread.messages.filter(seen_at__isnull=True).exclude(sender=current_user).update(
        seen_at=timezone.now()
    )


def _display_name(user):
    profile = getattr(user, "profile", None)
    if profile and profile.display_name:
        return profile.display_name
    return user.username


@require_GET
@csrf_exempt
def health_check(request):
    """
    Health check endpoint for load balancers and monitoring.
    Returns JSON with database connectivity and basic system status.
    """
    # Check database connectivity
    db_status = "healthy"
    db_error = None
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception as e:
        db_status = "unhealthy"
        db_error = str(e)

    # Check cache connectivity
    cache_status = "healthy"
    cache_error = None
    try:
        from django.core.cache import cache
        cache.set("health_check", "ok", 10)
        if cache.get("health_check") != "ok":
            cache_status = "unhealthy"
            cache_error = "Cache read/write failed"
    except Exception as e:
        cache_status = "unhealthy"
        cache_error = str(e)

    # Overall status
    status = "healthy" if all(s == "healthy" for s in [db_status, cache_status]) else "unhealthy"

    response_data = {
        "status": status,
        "checks": {
            "database": {
                "status": db_status,
                "error": db_error,
            },
            "cache": {
                "status": cache_status,
                "error": cache_error,
            },
        },
        "timestamp": timezone.now().isoformat(),
    }

    status_code = 200 if status == "healthy" else 503
    return JsonResponse(response_data, status=status_code)


@require_POST
@csrf_exempt
def csp_report(request):
    """
    CSP violation report endpoint.
    Receives JSON reports from browsers when CSP is violated.
    """
    import json
    import logging

    logger = logging.getLogger("csp")
    try:
        report = json.loads(request.body)
        logger.warning("CSP Violation", extra={"csp_report": report})
    except json.JSONDecodeError:
        logger.error("Invalid CSP report JSON")

    return JsonResponse({"status": "received"}, status=204)
