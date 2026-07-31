from django.db import models
from django.core.exceptions import ValidationError, ObjectDoesNotExist
from django.contrib.auth.models import User
# FIXED: Points to the institutions app where we just built the models
from institutions.models import Room, Group, Unit 

class Timetable(models.Model):
    # --- Flexible Semester Logic ---
    SEMESTER_CHOICES = [
        ('JAN-MAR', 'January - March'),
        ('MAY-AUG', 'May - August'),
        ('SEP-DEC', 'September - December'),
    ]
    semester = models.CharField(max_length=20, choices=SEMESTER_CHOICES, default='JAN-MAR')
    year = models.IntegerField(default=2026)

    exam_date = models.DateField(null=True, blank=True, help_text="Required if this is an exam.")

    DAYS_OF_WEEK = (
        ('MON', 'Monday'),
        ('TUE', 'Tuesday'),
        ('WED', 'Wednesday'),
        ('THU', 'Thursday'),
        ('FRI', 'Friday'),
    )

    # Core Relationships
    unit = models.ForeignKey(Unit, on_delete=models.CASCADE)
    
    # UPDATE: Made lecturer optional at the database level
    lecturer = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    room = models.ForeignKey(Room, on_delete=models.SET_NULL, null=True, blank=True)
    
    class_group = models.ForeignKey(
        Group, 
        on_delete=models.CASCADE,
        help_text="Select the group registered in the Institutions app"
    )
    
    student_count = models.PositiveIntegerField(default=0)
    day = models.CharField(max_length=3, choices=DAYS_OF_WEEK)
    start_time = models.TimeField()
    end_time = models.TimeField()

    is_exam = models.BooleanField(default=False)
    # Ensure 'accounts' app exists and has a Profile model
    invigilator = models.ForeignKey(
        'accounts.Profile', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='invigilations'
    )

    def clean(self):
        # 0. SAFEGUARD: Stop immediately if crucial foreign keys aren't set yet.
        # This prevents the RelatedObjectDoesNotExist crash during form submission.
        try:
            _ = self.unit
            _ = self.class_group
            _ = self.lecturer
        except ObjectDoesNotExist:
            return # Let the form handle the 'required field' error.

        # 1. Basic checks
        if not self.day or not self.start_time or not self.end_time:
            return

        if self.start_time >= self.end_time:
            raise ValidationError("Start time must be before end time.")

        # 2. Room Conflict (Scoped by Semester/Year)
        if self.room:
            # Capacity check (COMMENTED OUT: The exam department manages logistics manually)
            # effective_capacity = self.room.capacity / 2 if self.is_exam else self.room.capacity
            # if self.student_count > effective_capacity:
            #     raise ValidationError(f"Capacity Error: {self.room.name} limit is {int(effective_capacity)} students for this mode.")

            room_conflict = Timetable.objects.filter(
                semester=self.semester,
                year=self.year,
                day=self.day,
                room=self.room,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            ).exclude(pk=self.pk)
            

        # 4. Class Group Conflict
        if self.class_group:
            group_conflict = Timetable.objects.filter(
                semester=self.semester,
                year=self.year,
                day=self.day,
                class_group=self.class_group,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time
            ).exclude(pk=self.pk)

            if group_conflict.exists():
                raise ValidationError(f"Group {self.class_group.name} is already in another class.")

    def __str__(self):
        # SAFE STRING: Won't crash the admin or forms if relationships are empty
        try:
            prefix = "EXAM: " if self.is_exam else ""
            return f"{prefix}{self.unit.name} - {self.class_group.name} ({self.semester} {self.year})"
        except ObjectDoesNotExist:
            return "Unsaved Timetable Entry"