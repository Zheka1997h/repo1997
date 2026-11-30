#####
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('email', 'username', 'is_confirmed', 'is_blocked', 'is_staff')
    list_filter = ('is_confirmed', 'is_blocked', 'is_staff')
    search_fields = ('email', 'username')
    ordering = ('email',)

    fieldsets = UserAdmin.fieldsets + (
        ('Дополнительно', {'fields': ('is_confirmed', 'is_blocked')}),
    )