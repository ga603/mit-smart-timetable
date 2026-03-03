from django.shortcuts import render
from django.db import models  # Essential to fix "name 'models' is not defined"
from django.db.models import Q 
from scheduler.models import Timetable 

def home(request):
    query = request.GET.get('q')
    day_filter = request.GET.get('day')
    
    # 1. Start with all schedules ordered by day and time
    # This ordering is crucial for the {% regroup %} tag in your index.html
    schedules = Timetable.objects.all().order_by('day', 'start_time')
    
    # 2. Apply search filter (Searching Unit, Group, or Lecturer details)
    if query:
        schedules = schedules.filter(
            models.Q(unit__name__icontains=query) | 
            models.Q(class_group__icontains=query) |
            models.Q(lecturer__username__icontains=query) |
            models.Q(lecturer__first_name__icontains=query) |
            models.Q(lecturer__last_name__icontains=query)
        )
    
    # 3. Apply day filter (e.g., Monday, Tuesday)
    if day_filter:
        schedules = schedules.filter(day=day_filter)
        
    # 4. Get the most recent entry for the "Last modified" dashboard notification
    last_updated = Timetable.objects.order_by('-id').first()

    return render(request, 'core/index.html', {
        'schedules': schedules,
        'last_updated': last_updated
    })