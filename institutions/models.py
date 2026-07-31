from django.db import models

class Department(models.Model):
    # Set unique=True to ensure HODs don't accidentally create duplicate departments
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Room(models.Model):
    name = models.CharField(max_length=100)
    capacity = models.PositiveIntegerField()
    is_lab = models.BooleanField(default=False)

    def __str__(self):
        return self.name

class Group(models.Model):
    name = models.CharField(max_length=100) 
    # Linked to Department so we can filter groups in the future if needed
    department = models.ForeignKey(
        Department, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        related_name='groups'
    )
    student_count = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name

class Unit(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    # The 'null=True' and 'blank=True' here allow you to add units first 
    # and assign departments later if you are in a rush.
    department = models.ForeignKey(
        Department, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True, 
        related_name='units'
    )

    def __str__(self):
        return f"{self.code} - {self.name}"
    
# Add this inside your Department class in institutions/models.py
@property
def has_conflicts(self):
    from scheduler.models import Timetable
    # This checks if any timetable entry in this department has a room conflict
    dept_slots = Timetable.objects.filter(unit__department=self, room__isnull=False)
    for slot in dept_slots:
        overlap = Timetable.objects.filter(
            day=slot.day,
            room=slot.room,
            semester=slot.semester,
            year=slot.year,
            start_time__lt=slot.end_time,
            end_time__gt=slot.start_time
        ).exclude(pk=slot.pk)
        if overlap.exists():
            return True
    return False