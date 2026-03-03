from django.db import models
from django.contrib.auth.models import User
from institutions.models import Department

class Unit(models.Model):
    UNIT_TYPES = (
        ('Theory', 'Theory'),
        ('Practical', 'Practical/Lab'),
    )
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    contact_hours = models.PositiveIntegerField(help_text="Hours per week")
    unit_type = models.CharField(max_length=20, choices=UNIT_TYPES)
    # We will use the built-in User model for Lecturers for now
    lecturer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, limit_choices_to={'is_staff': True})

    def __str__(self):
        return f"{self.code} - {self.name}"