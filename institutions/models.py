from django.db import models

class Department(models.Model):
    name = models.CharField(max_length=100) # e.g., Electrical, ICT
    code = models.CharField(max_length=10, unique=True)

    def __str__(self):
        return self.name

class Course(models.Model):
    department = models.ForeignKey(Department, on_delete=models.CASCADE)
    name = models.CharField(max_length=100) # e.g., Diploma in Electrical Power
    code = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return f"{self.code} - {self.name}"

class Room(models.Model):
    ROOM_TYPES = (
        ('Classroom', 'General Classroom'),
        ('Lab', 'Computer Lab'),
        ('Workshop', 'Engineering Workshop'),
    )
    name = models.CharField(max_length=50) # e.g., Room A1
    capacity = models.IntegerField()
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES)

    def __str__(self):
        return f"{self.name} ({self.room_type})"