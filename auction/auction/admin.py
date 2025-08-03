from django.contrib import admin
from .models import *

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'last_name', 'first_name', 'citizenship', 'phone', 'is_approved')
    list_filter = ('citizenship', 'is_approved', 'created_at')
    search_fields = ('user__username', 'last_name', 'first_name', 'phone')
    actions = ['approve_users']
    
    def approve_users(self, request, queryset):
        queryset.update(is_approved=True)
    approve_users.short_description = "Подтвердить выбранных пользователей"

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)

class LotImageInline(admin.TabularInline):
    model = LotImage
    extra = 1

@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'starting_price', 'current_price', 'status', 'views', 'created_at')
    list_filter = ('status', 'category', 'created_at')
    search_fields = ('title', 'description')
    inlines = [LotImageInline]
    readonly_fields = ('views', 'current_price')

@admin.register(Bid)
class BidAdmin(admin.ModelAdmin):
    list_display = ('lot', 'user', 'amount', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('lot__title', 'user__username')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'type', 'title', 'is_read', 'created_at')
    list_filter = ('type', 'is_read', 'created_at')
    search_fields = ('user__username', 'title')

@admin.register(Chat)
class ChatAdmin(admin.ModelAdmin):
    list_display = ('user', 'admin', 'subject', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('user__username', 'admin__username', 'subject')

@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ('chat', 'sender', 'message', 'created_at', 'is_read')
    list_filter = ('is_read', 'created_at')
    search_fields = ('chat__subject', 'sender__username', 'message')
