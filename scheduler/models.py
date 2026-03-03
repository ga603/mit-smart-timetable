from django.db import models
from django.core.exceptions import ValidationError
from institutions.models import Room
from curriculum.models import Unit
from django.contrib.auth.models import User

class Timetable(models.Model):
    DAYS_OF_WEEK = (
        ('MON', 'Monday'),
        ('TUE', 'Tuesday'),
        ('WED', 'Wednesday'),
        ('THU', 'Thursday'),
        ('FRI', 'Friday'),
    )

    unit = models.ForeignKey(Unit, on_delete=models.CASCADE)
    lecturer = models.ForeignKey(User, on_delete=models.CASCADE)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    
    # REMOVED static choices to accommodate any group added at the backend
    class_group = models.CharField(
        max_length=50, 
        help_text="Enter or select the specific class group (e.g., AEE, CEE 2, DEE 1)"
    )
    
    student_count = models.PositiveIntegerField(
        help_text="Number of students expected for this session",
        default=0
    )
    day = models.CharField(max_length=3, choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()

    def clean(self):
        # Prevent crash if fields are empty
        if not self.day or not self.start_time or not self.end_time:
            return

        # Ensure start is before end
        if self.start_time >= self.end_time:
            raise ValidationError("Start time must be before end time.")

        # 1. Check Room Conflict
        if self.room:
            room_conflict = Timetable.objects.filter(
                day=self.day,
                room=self.room,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            ).exclude(pk=self.pk)
            
            if room_conflict.exists():
                raise ValidationError(f"Conflict: Room {self.room} is already occupied.")

            # Capacity Check
            if self.student_count > self.room.capacity:
                raise ValidationError(
                    f"Capacity Error: {self.room.name} can only hold {self.room.capacity} students, "
                    f"but you entered {self.student_count}."
                )

        # 2. Check Lecturer Conflict
        if self.lecturer:
            lect_conflict = Timetable.objects.filter(
                day=self.day,
                lecturer=self.lecturer,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            ).exclude(pk=self.pk)
            
            if lect_conflict.exists():
                raise ValidationError(f"Conflict: Lecturer {self.lecturer} is busy.")

        # 3. Check Class Group Conflict
        if self.class_group:
            group_conflict = Timetable.objects.filter(
                day=self.day,
                class_group=self.class_group,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            ).exclude(pk=self.pk)

            if group_conflict.exists():
                raise ValidationError(f"Conflict: Group {self.class_group} is already in another class.")

    def __str__(self):
        # Changed get_class_group_display() to self.class_group since choices are gone
        return f"{self.unit.name} - {self.class_group} ({self.day})"