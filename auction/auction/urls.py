from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from auction import views  # Исправляем импорт
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # URL-паттерны для аутентификации
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('password_change/', auth_views.PasswordChangeView.as_view(), name='password_change'),
    path('password_change/done/', auth_views.PasswordChangeDoneView.as_view(), name='password_change_done'),
    path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
    
    # Основные страницы
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('search/', views.search_lots, name='search_lots'),
    path('lot/<int:pk>/', views.lot_detail, name='lot_detail'),
    path('lot/<int:lot_id>/bid/', views.place_bid, name='place_bid'),
    path('lot/<int:lot_id>/wishlist/', views.toggle_wishlist, name='toggle_wishlist'),
    path('lot/<int:lot_id>/tracking/', views.toggle_tracking, name='toggle_tracking'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('notifications/', views.notifications, name='notifications'),
    
    # Админ панель
    path('admin-panel/lots/', views.admin_lots, name='admin_lots'),
    path('admin-panel/add-lot/', views.add_lot, name='add_lot'),
    path('admin-panel/lot/<int:lot_id>/images/', views.add_lot_images, name='add_lot_images'),
    path('admin-panel/users/', views.admin_users, name='admin_users'),
    path('admin-panel/approve-user/<int:user_id>/', views.approve_user, name='approve_user'),
    path('admin-panel/chats/', views.admin_chats, name='admin_chats'),
    path('admin-panel/create-chat/<int:user_id>/', views.create_chat, name='create_chat'),
    
    # Чаты
    path('chat/<int:chat_id>/', views.chat_detail, name='chat_detail'),
    path('my-chats/', views.user_chats, name='user_chats'),
    path('api/notification-counts/', views.notification_counts, name='notification_counts'),
    path('api/mark-notifications-read/', views.mark_notifications_read, name='mark_notifications_read'),
    path('chat/<int:chat_id>/', views.chat_detail, name='chat_detail'),
    path('chat/<int:chat_id>/check-messages/', views.check_new_messages, name='check_new_messages'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATICFILES_DIRS[0] if settings.STATICFILES_DIRS else settings.STATIC_ROOT)
