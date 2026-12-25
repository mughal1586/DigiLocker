from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Profile / Security', {'fields': ('phone_number', 'mfa_enabled', 'email_verified', 'theme_preference')}),
    )
    list_display = ('username', 'email', 'is_staff', 'mfa_enabled', 'theme_preference')
