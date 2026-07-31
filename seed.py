import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from institutions.models import Department, Unit

# 1. Create Departments
eng, _ = Department.objects.get_or_create(name="School of Engineering")
health, _ = Department.objects.get_or_create(name="Applied & Health Sciences")

# 2. Add Engineering Units
units_data = [
    ('MICR-25', 'Microprocessor Technology'),
    ('ANAL-76', 'Analogue Electronics'),
    ('ELEC-77', 'Electrical Installation I'),
    ('POWE453', 'Power Gen. & Transmission'),
]

for code, name in units_data:
    Unit.objects.get_or_create(code=code, name=name, department=eng)

print("Database Sync Complete! Units are now linked to Engineering.")