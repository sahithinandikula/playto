from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import KYCSubmission, NotificationEvent, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Playto Pay", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Playto Pay", {"fields": ("role",)}),)
    list_display = ("username", "email", "role", "is_staff")


@admin.register(KYCSubmission)
class KYCSubmissionAdmin(admin.ModelAdmin):
    list_display = ("id", "merchant", "status", "business_name", "submitted_at", "updated_at")
    list_filter = ("status", "business_type")
    search_fields = ("merchant__username", "full_name", "business_name", "email")


@admin.register(NotificationEvent)
class NotificationEventAdmin(admin.ModelAdmin):
    list_display = ("id", "merchant", "event_type", "timestamp")
    list_filter = ("event_type",)
