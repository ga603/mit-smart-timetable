from django.contrib import admin
from .models import Timetable

@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ('unit', 'class_group', 'day', 'start_time', 'room', 'lecturer', 'invigilator', 'is_exam')
    list_filter = ('is_exam', 'day', 'room', 'invigilator')
    search_fields = ('unit__name', 'lecturer__username', 'invigilator__username')

# MAKE SURE THERE IS NO admin.site.register(Timetable) BELOW THIS