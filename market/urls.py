from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .forms import EmailLoginForm

urlpatterns = [
    path('', views.home, name='home'),
    path('item/<int:listing_id>/', views.listing_detail, name='listing_detail'),
    path('liked/', views.liked_items, name='liked_items'),
    path('chats/', views.chats, name='chats'),
    path('profile/', views.profile, name='profile'),
    path('cabinet/', views.cabinet, name='cabinet'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(
        template_name='login.html',
        authentication_form=EmailLoginForm
    ), name='login'),

    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('profile/edit/', views.edit_profile, name='edit_profile'),
    path('like/<int:listing_id>/', views.toggle_like, name='toggle_like'),
    path('add/', views.add_listing, name='add_listing'),
    path('edit/<int:listing_id>/', views.edit_listing, name='edit_listing'),
    path('publish/<int:listing_id>/', views.publish_listing, name='publish_listing'),
    path('delete/<int:listing_id>/', views.delete_listing, name='delete_listing'),
    path('checkout/<int:listing_id>/', views.checkout, name='checkout'),
    path('seller/<str:username>/', views.seller_profile, name='seller_profile'),
    path('review/<int:order_id>/', views.leave_review, name='leave_review'),
    path('notification/<int:notification_id>/', views.read_notification, name='read_notification'),
    path('start_chat/<str:username>/', views.start_chat, name='start_chat'),
    path('chat/<int:conversation_id>/', views.chat_room, name='chat_room'),
]