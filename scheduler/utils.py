from institutions.models import Room
from .models import Timetable

def find_available_room(day, start_time, end_time, student_count, semester, year, is_exam=False, exclude_id=None):
    """
    Finds a suitable room based on capacity and schedule conflicts.
    exclude_id: prevents a saved entry from 'conflicting' with itself.
    """
    # 1. Filter rooms by capacity (EXAM 50% rule removed as requested)
    suitable_rooms = Room.objects.filter(capacity__gte=student_count).order_by('capacity')
    
    for room in suitable_rooms:
        # 2. Check for time conflicts
        conflict = Timetable.objects.filter(
            room=room,
            day=day,
            semester=semester,
            year=year,
            start_time__lt=end_time,
            end_time__gt=start_time
        )
        
        # If we are editing/re-allocating an existing entry, ignore its own old slot
        if exclude_id:
            conflict = conflict.exclude(pk=exclude_id)

        if not conflict.exists():
            return room
            
    return None

def generate_automated_schedule(timetable_id):
    """
    Automates room allocation for a specific timetable entry.
    This is the function your views.py is currently missing.
    """
    try:
        entry = Timetable.objects.get(id=timetable_id)
        
        # Attempt to find a room using our smart logic
        suggested_room = find_available_room(
            day=entry.day,
            start_time=entry.start_time,
            end_time=entry.end_time,
            student_count=entry.student_count,
            semester=entry.semester,
            year=entry.year,
            is_exam=entry.is_exam
        )
        
        if suggested_room:
            entry.room = suggested_room
            entry.save()
            return True, f"Allocated to {suggested_room.name}"
        
        return False, "No available room matches the capacity/time requirements."
    
    except Timetable.DoesNotExist:
        return False, "Timetable entry not found."