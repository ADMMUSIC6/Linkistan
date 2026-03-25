from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone
from datetime import timedelta
from django.utils import translation

class Contact(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_contacts")
    contact = models.ForeignKey(User, on_delete=models.CASCADE, related_name="contact_of")

    def __str__(self):
        return f"{self.user} -> {self.contact}"


class Message(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_messages")
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="received_messages")
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    def __str__(self):
        return f"{self.sender} -> {self.receiver}"


class Profile(models.Model): 
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    profile_photo = models.ImageField(
        upload_to="profile_pics/",
        default="default.png"
    )
    is_private = models.BooleanField(default=False)  
    bio = models.TextField(blank=True)
    is_online = models.BooleanField(default=False)
    account_type = models.CharField(
    max_length=20,
    choices=[("personal", "Personal"), ("creator", "Creator"), ("business", "Business")],
    default="personal"
)

    notifications_enabled = models.BooleanField(default=True)

    language = models.CharField(
    max_length=20,
    default="English"
)
def __str__(self):
        return self.user.username
class Post(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    image = models.ImageField(upload_to="posts/")
    caption = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.user.username


class Follow(models.Model):

    follower = models.ForeignKey(
        User,
        related_name="following",
        on_delete=models.CASCADE
    )

    following = models.ForeignKey(
        User,
        related_name="followers",
        on_delete=models.CASCADE
    )

    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("follower", "following")

    def __str__(self):
        return f"{self.follower} follows {self.following}"

class Like(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, blank=True)
    reel = models.ForeignKey("Reel", on_delete=models.CASCADE, null=True, blank=True)
    class Meta:
        unique_together = ("user", "post")

    def __str__(self):
        return f"{self.user} likes {self.post}"

class Comment(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)

    post = models.ForeignKey("Post", on_delete=models.CASCADE, null=True, blank=True)
    reel = models.ForeignKey("Reel", on_delete=models.CASCADE, null=True, blank=True)

    text = models.TextField()

    def __str__(self):
        return self.text
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()

def save(self, *args, **kwargs):
    if self.follower == self.following:
        raise ValueError("Users cannot follow themselves.")
    super().save(*args, **kwargs)

class ChatRequest(models.Model):

    sender = models.ForeignKey(
        User,
        related_name="sent_requests",
        on_delete=models.CASCADE
    )

    receiver = models.ForeignKey(
        User,
        related_name="received_requests",
        on_delete=models.CASCADE
    )

    status = models.CharField(
        max_length=10,
        choices=[
            ("pending","Pending"),
            ("accepted","Accepted"),
            ("declined","Declined")
        ],
        default="pending"
    )

    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.sender} → {self.receiver} ({self.status})"
    

class Story(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    image = models.ImageField(upload_to="stories/")
    created_at = models.DateTimeField(auto_now_add=True)

    def is_expired(self):
        return self.created_at < timezone.now() - timedelta(hours=24)    
    
class Reel(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="reels"   # 👈 FIX 1
    )
    created_at = models.DateTimeField(auto_now_add=True)

    video = models.FileField(upload_to="reels/")
    caption = models.TextField()

    likes = models.ManyToManyField(
        User,
        related_name="liked_reels",   # 👈 FIX 2
        blank=True
    )
class Block(models.Model):
    blocker = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocking")
    blocked = models.ForeignKey(User, on_delete=models.CASCADE, related_name="blocked_by")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.blocker} blocked {self.blocked}"
    
class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ("follow", "Follow"),
        ("like", "Like"),
        ("message", "Message"),
    )

    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name="sent_notifications")
    receiver = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")

    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)

    post = models.ForeignKey(Post, on_delete=models.CASCADE, null=True, blank=True)
    reel = models.ForeignKey(Reel, on_delete=models.CASCADE, null=True, blank=True)

    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)    


class UserLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            lang = getattr(request.user.profile, "language", "en")
            translation.activate(lang)
            request.LANGUAGE_CODE = lang

        return self.get_response(request)