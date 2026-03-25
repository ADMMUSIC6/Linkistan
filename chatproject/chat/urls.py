from django.urls import path
from . import views

urlpatterns = [
    path("",views.chat_home,name="chat_home"),
  path("register/", views.register, name="register"),   # ADD THIS
path("chat/", views.chat, name="chat"),
path("chat/<str:username>/", views.chat, name="chat_user"),      
path('logout/', views.logout_view, name='logout'),
      path("add-story/", views.add_story, name="add_story"),   
      path("profile/<str:username>/", views.profile, name="profile"),
      path("add/<str:username>/",views.add_contact,name="add_contact"),
      path("dashboard/", views.Dashboard, name="dashboard"),
      path("stories/<int:user_id>/", views.view_story, name="view_story"),
path("follow/<str:username>/", views.follow_user, name="follow"),
path("like/<int:post_id>/", views.like_post, name="like"),
path("comment/<int:post_id>/", views.add_comment, name="comment"),
path("create_post/", views.create_post, name="create_post"),
path("chat-request/<str:username>/", views.send_chat_request, name="send_chat_request"),
path("requests/", views.chat_requests, name="chat_requests"),
path("accept-request/<int:req_id>/", views.accept_request, name="accept_request"),
path("decline-request/<int:req_id>/", views.decline_request, name="decline_request"),
path("delete-post/<int:post_id>/", views.delete_post, name="delete_post"),
path("reels/", views.reels_view, name="reels_view"),
path("upload-reel/", views.upload_reel, name="upload_reel"),
path("reel-comment/<int:reel_id>/", views.reel_comment),
path("like-reel/<int:reel_id>/", views.like_reel, name="like_reel"),
path("explore/", views.explore, name="explore"),
path("block/<str:username>/", views.block_user, name="block_user"),
path("settings/", views.settings_view, name="settings"),
path("delete-account/", views.delete_account, name="delete_account"),
path("unblock/<int:user_id>/", views.unblock_user, name="unblock_user"), 
]
