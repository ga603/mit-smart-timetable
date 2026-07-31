from django.contrib.auth.models import Group as AuthGroup
from django.contrib.auth.admin import GroupAdmin
from django.contrib import admin  # <--- MOVE THIS UP HERE

# Unregister the default Django Group model so it hides from the admin panel
admin.site.unregister(AuthGroup)
from .models import Department, Room, Group, Unit

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)
    ordering = ('name',)

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity', 'is_lab')
    list_filter = ('is_lab',)
    search_fields = ('name',)

@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    # Added 'department' to list_display so you see the link immediately
    list_display = ('name', 'department', 'student_count')
    list_filter = ('department',)
    search_fields = ('name',)

@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    # This is the most important part for your current setup
    list_display = ('code', 'name', 'department')
    
    # Allows you to filter the long list of 18+ units by Department on the right side
    list_filter = ('department',)
    
    # Search by both code (e.g., 'ELEC') or name (e.g., 'Maths')
    search_fields = ('code', 'name')
    ordering = ('department', 'code')

    # Optional: Dynamic grouping in the admin
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)