from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import LoginThrottle, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Profile / Security', {'fields': ('phone_number', 'mfa_enabled', 'email_verified', 'theme_preference', 'deactivated_at', 'deletion_requested_at')}),
    )
    list_display = ('username', 'email', 'is_staff', 'is_active', 'mfa_enabled', 'email_verified', 'theme_preference')


@admin.register(LoginThrottle)
class LoginThrottleAdmin(admin.ModelAdmin):
    list_display = ('identifier', 'failed_count', 'locked_until', 'last_failed_at', 'updated_at')
    search_fields = ('identifier',)
    readonly_fields = ('identifier', 'failed_count', 'locked_until', 'last_failed_at', 'updated_at')

    def has_add_permission(self, request):
        return False
