from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import logout
from django.db.models import Q
import random
import cv2
from django.views.decorators.http import require_POST
from .models import Reel
from .models import Post, Follow
from django.utils import timezone
from datetime import timedelta
from .models import Story
from django.http import HttpResponseForbidden
from .models import Comment
from django.utils import translation
from django.http import JsonResponse,HttpResponse
from .models import (
    Contact,
    Message,
    Post,
    Profile,
    Follow,
    Like,
    Comment,
    ChatRequest,
    Reel,
    Notification,
    Block
)
def get_blocked_users(user):
    return Block.objects.filter(blocker=user).values_list("blocked", flat=True)

@login_required
def chat(request, username=None):
    other_user = None 
    if username:
     other_user = get_object_or_404(User, username=username)

    if Block.objects.filter(blocker=request.user, blocked=other_user).exists():
        return redirect("chat_home")

    if Block.objects.filter(blocker=other_user, blocked=request.user).exists():
        return redirect("chat_home")
    profile = request.user.profile   

    contacts = Contact.objects.filter(user=request.user)

    other_user = None
    messages = []

    if username:
        other_user = get_object_or_404(User, username=username)

        messages = Message.objects.filter(
            sender__in=[request.user, other_user],
            receiver__in=[request.user, other_user]
        ).order_by("timestamp")

        Message.objects.filter(
            sender=other_user,
            receiver=request.user,
            is_read=False
        ).update(is_read=True)

    requests = ChatRequest.objects.filter(
    receiver=request.user,
    status="pending" 
)
    context = {
        "contacts": contacts,
        "other_user": other_user,
        "messages": messages,
          "profile": request.user.profile, 
        "requests": requests
    }

    return render(request, "chat/home.html", context)

def logout_view(request):
    logout(request)
    return redirect('login')

def register(request):

    if request.method == "POST":
        form = UserCreationForm(request.POST)

        if form.is_valid():
            form.save()
            return redirect("/accounts/login/")

    else:
        form = UserCreationForm()

    return render(request, "registration/register.html", {"form": form})

@login_required
def chat_home(request):
    
    following_users = list(
        Follow.objects.filter(
            follower=request.user
        ).values_list("following", flat=True)
    )

    suggested_users = User.objects.exclude(
        id=request.user.id
    ).select_related("profile")
    contacts = Contact.objects.filter(user=request.user)
    blocked_users = get_blocked_users(request.user)

    posts = Post.objects.exclude(user__in=blocked_users).order_by("-created_at")
    profile = request.user.profile   

    return render(request,"chat/Dashbored.html",{
        "contacts": contacts,
        "profile": profile,
          "posts": posts,
                "suggested_users": suggested_users,
        "following_users": following_users,
    })


@login_required
def chat_room(request, username):

    user = get_object_or_404(User, username=username)
    users = User.objects.exclude(id=request.user.id)

    # check if chat request is accepted
    allowed = ChatRequest.objects.filter(
        sender=user,
        receiver=request.user,
        status="accepted"
    ).exists() or ChatRequest.objects.filter(
        sender=request.user,
        receiver=user,
        status="accepted"
    ).exists()

    if not allowed:
        return redirect("profile", username=username)

    messages = Message.objects.filter(
        sender__in=[request.user, user],
        receiver__in=[request.user, user]
    ).order_by("timestamp")

    # auto add contacts
    Contact.objects.get_or_create(user=request.user, contact=user)
    Contact.objects.get_or_create(user=user, contact=request.user)

    if request.method == "POST":

        text = request.POST.get("message")

        if text:
            Message.objects.create(
                sender=request.user,
                receiver=user,
                message=text
            )

        return redirect("chat_room", username=username)

    context = {
        "other_user": user,
        "messages": messages
    }

    return render(request, "chat/chatroom.html", context)

@login_required
def users_list(request):

    users = User.objects.exclude(id=request.user.id)

    return render(request,"chat/users.html",{
        "users":users
    })


@login_required
def add_contact(request,username):

    other = get_object_or_404(User,username=username)

    Contact.objects.get_or_create(
        user=request.user,
        contact=other
    )

    return redirect("chat_home")


def profile(request, username):

    user = get_object_or_404(User, username=username)

    # ensure profile exists
    profile, created = Profile.objects.get_or_create(user=user)

    posts = Post.objects.filter(user=user).order_by("-created_at")

    followers_count = Follow.objects.filter(following=user).count()
    following_count = Follow.objects.filter(follower=user).count()

    is_following = False

    if Block.objects.filter(blocker=request.user, blocked=user).exists():
        return HttpResponseForbidden("You blocked this user")

    if Block.objects.filter(blocker=user, blocked=request.user).exists():
        return HttpResponseForbidden("You are blocked by this user")
    if request.user.is_authenticated:
        is_following = Follow.objects.filter(
            follower=request.user,
            following=user
        ).exists()

    # only allow editing own profile
    if request.user == user and request.method == "POST":
        bio = request.POST.get("bio")
        photo = request.FILES.get("photo")

        if bio:
            profile.bio = bio

        if photo:
            profile.profile_photo = photo   # keep this name consistent

        profile.save()

    return render(request, "chat/profile.html", {
        "profile_user": user,
        "profile": profile,
        "posts": posts,
        "followers_count": followers_count,
        "following_count": following_count,
        "is_following": is_following
    })

@login_required
def Dashboard(request):

    # 🔥 1. get last 24h stories
    recent_stories = Story.objects.filter(
        created_at__gte=timezone.now() - timedelta(hours=24)
    )

    active_user_ids = recent_stories.values_list("user_id", flat=True).distinct()

    story_users = User.objects.filter(
        id__in=active_user_ids
    ).exclude(
        id=request.user.id
    ).select_related("profile").order_by("-id")

    has_story = recent_stories.filter(
        user=request.user
    ).exists()


    blocked_users = get_blocked_users(request.user)

    posts = Post.objects.exclude(user__in=blocked_users).order_by("-created_at")

    # 🔥 6. following list (for buttons)
    following_users = list(
        Follow.objects.filter(
            follower=request.user
        ).values_list("following", flat=True)
    )


    # 🔥 7. suggestions (exclude yourself)
    suggested_users = User.objects.exclude(
        id=request.user.id
    ).select_related("profile")


    return render(request, "chat/Dashbored.html", {
        "posts": posts,
        "story_users": story_users,
        "has_story": has_story,
        "suggested_users": suggested_users,
        "profile": request.user.profile,
        "following_users": following_users,
    })

@login_required
@require_POST
def follow_user(request, username):

    user_to_follow = User.objects.get(username=username)

    follow, created = Follow.objects.get_or_create(
        follower=request.user,
        following=user_to_follow
    )

    if not created:
        follow.delete()
        return JsonResponse({"following": False})
    else:
        return JsonResponse({"following": True})
    

@login_required  
def like_post(request, post_id):

    post = Post.objects.get(id=post_id)

    like, created = Like.objects.get_or_create(
        user=request.user,
        post=post
    )

    if not created:
        like.delete()
        liked = False
    else:
        liked = True

    count = Like.objects.filter(post=post).count()

    return JsonResponse({
        "liked": liked,
        "count": count
    })
@login_required
def add_comment(request, post_id):
    if request.method == "POST":
        text = request.POST.get("comment")
        post = Post.objects.get(id=post_id)

        comment = Comment.objects.create(
            user=request.user,
            post=post,
            text=text
        )

        return JsonResponse({
            "user": request.user.username,
            "text": comment.text
        })

    return JsonResponse({"error": "Invalid request"}, status=400)
@login_required
def create_post(request):

    if request.method == "POST":

        image = request.FILES.get("image")
        caption = request.POST.get("caption")

        Post.objects.create(
            user=request.user,
            image=image,
            caption=caption
        )

        return redirect("dashboard")

    return render(request, "chat/create_post.html")

@login_required
@require_POST   # 🔥 IMPORTANT
def delete_post(request, post_id):

    post = get_object_or_404(Post, id=post_id)

    if post.user == request.user:
        post.delete()

    return redirect("profile", username=request.user.username)
@login_required
def my_profile(request):

    profile = request.user.profile

    if request.method == "POST":

        bio = request.POST.get("bio")
        photo = request.FILES.get("photo")

        profile.bio = bio

        if photo:
            profile.profile_photo = photo

        profile.save()

    context = {
        "profile": profile
    }

    return render(request, "chat/profile.html", context)

@login_required
def send_chat_request(request, username):

    user = get_object_or_404(User, username=username)

    ChatRequest.objects.get_or_create(
        sender=request.user,
        receiver=user
    )
     
    return redirect("profile", username=username)


@login_required
def chat_requests(request):

    requests = ChatRequest.objects.filter(
        receiver=request.user,
        status="pending"
    )

    return render(request,"chat/home.html",{
        "requests":requests
    })

@login_required
def accept_request(request, req_id):

    req = ChatRequest.objects.get(id=req_id)

    req.status = "accepted"
    req.save()

    Contact.objects.get_or_create(user=req.sender, contact=req.receiver)
    Contact.objects.get_or_create(user=req.receiver, contact=req.sender)

    return redirect("chat")

@login_required
def decline_request(request, req_id):

    req = ChatRequest.objects.get(id=req_id)

    req.status = "declined"
    req.save()

    return redirect("chat")
@login_required
def add_story(request):
    if request.method == "POST":
        file = request.FILES.get("file")   # ✅ FIX

        if file:
            Story.objects.create(
                user=request.user,
                image=file
            )

    return redirect("dashboard")
@login_required
def view_story(request, user_id):

    stories = Story.objects.filter(
        user_id=user_id,
        created_at__gte=timezone.now() - timedelta(hours=24)
    ).order_by("created_at")

    return render(request, "chat/story_content.html", {
        "stories": stories,
        "user": User.objects.get(id=user_id)
    })
@login_required
def like_reel(request, reel_id):
    reel = Reel.objects.get(id=reel_id)
    user = request.user

    if user in reel.likes.all():
        reel.likes.remove(user)
        liked = False
    else:
        reel.likes.add(user)
        liked = True

    return JsonResponse({
        "liked": liked,
        "count": reel.likes.count()
    })
@login_required
def reels_view(request):
    reels = Reel.objects.select_related("user", "user__profile").all().order_by("-created_at")
    return render(request, "chat/reels.html", {
        "reels": reels,
        "profile": request.user.profile
    
    })

@login_required
def upload_reel(request):

    if request.method == "POST":
        video = request.FILES.get("video")
        caption = request.POST.get("caption")

        if video:
            # 🔥 SAVE TEMP FILE
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False) as tmp:
                for chunk in video.chunks():
                    tmp.write(chunk)
                tmp_path = tmp.name

            cap = cv2.VideoCapture(tmp_path)
            fps = cap.get(cv2.CAP_PROP_FPS)
            frames = cap.get(cv2.CAP_PROP_FRAME_COUNT)

            duration = frames / fps if fps else 0

            if duration > 60:
                return HttpResponse("Video must be under 60 seconds")

            Reel.objects.create(
                user=request.user,
                video=video,
                caption=caption
            )

        return redirect("reels_view")
@login_required
@require_POST
def reel_comment(request, reel_id):

    text = request.POST.get("comment")

    if not text:
        return JsonResponse({"error": "Empty comment"}, status=400)

    comment = Comment.objects.create(
        user=request.user,
        reel_id=reel_id,
        text=text
    )

    return JsonResponse({
        "user": comment.user.username,
        "text": comment.text
    })



@login_required
def explore(request):
    query = request.GET.get("q")

    blocked_users = get_blocked_users(request.user)

    posts = Post.objects.exclude(user__in=blocked_users)
    users = User.objects.exclude(id__in=blocked_users).exclude(id=request.user.id)
    if query:
        posts = posts.filter(
            Q(caption__icontains=query) |
            Q(user__username__icontains=query)
        )

        users = users.filter(
            username__icontains=query
        )

    reels = Reel.objects.all().order_by("-created_at")[:8]

    return render(request, "chat/explore.html", {
        "posts": posts,
        "users": users,
        "reels": reels,
        "query": query,
        "profile": request.user.profile
    })


@login_required
def settings_view(request):
    profile = request.user.profile
    blocked_users = Block.objects.filter(blocker=request.user)

    if request.method == "POST":
        profile.is_private = request.POST.get("is_private") == "on"
        profile.notifications_enabled = request.POST.get("notifications") == "on"

        lang = request.POST.get("language")

        if lang:
            profile.language = lang
            translation.activate(lang)
            request.session['django_language'] = lang

        profile.save()

        return redirect("settings")   # ✅ always redirect after POST

    return render(request, "chat/settings.html", {
        "profile": profile,
        "blocked_users": blocked_users
    })


@login_required
def unblock_user(request, user_id):
    Block.objects.filter(
        blocker=request.user,
        blocked_id=user_id
    ).delete()

    return JsonResponse({"unblocked": True})
@login_required
def block_user(request, username):

    user_to_block = get_object_or_404(User, username=username)

    Block.objects.get_or_create(
        blocker=request.user,
        blocked=user_to_block
    )

    return JsonResponse({"blocked": True})

@login_required
def delete_account(request):
    request.user.delete()
    return redirect("login")
