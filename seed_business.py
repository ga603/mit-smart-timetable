import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings') 
django.setup()

from django.contrib.auth.models import User
from institutions.models import Department, Room, Group, Unit

def seed_business_department():
    print("💼 Starting School of Business Education Seed...")

    # 1. GET EXISTING DEPARTMENT
    # Using your exact name. If it exists, it links to it. If not, it creates it.
    dept_name = 'School of Business Education'
    dept = Department.objects.filter(name__iexact=dept_name).first()
    if not dept:
        dept = Department.objects.create(name=dept_name)
        print(f"Created Department: {dept.name}")
    else:
        print(f"Linked to existing Department: {dept.name}")

    # 2. CREATE ROOMS (Bulletproof against duplicates)
    rooms = ['MIT 1', 'MIT 2', 'MIT 3', 'MIT 6', 'MIT 8', 'MIT 9', 'MIT 10', 'MIT 12', 
             'AFC 1', 'AFC 2', 'AFC 3', 'J2', 'LAB 1', 'LAB 2']
    for r_name in rooms:
        if not Room.objects.filter(name=r_name).exists():
            Room.objects.create(name=r_name, capacity=40)
    print(f"Verified {len(rooms)} Rooms.")

    # 3. CREATE LECTURERS (Bulletproof)
    lecturers = [
        'Boniface', 'Kelvin', 'Mary', 'Theresia', 'Judy', 'Faith', 'Peter', 
        'Alex', 'Elizabeth', 'Kenwel', 'Biwott', 'Kimanzi', 'Enock', 'Franciscah', 'Esther'
    ]
    for l_name in lecturers:
        username = l_name.lower()
        user = User.objects.filter(username=username).first()
        if not user:
            user = User.objects.create_user(
                username=username, 
                email=f"{username}@mit.ac.ke", 
                password='mit12345',
                first_name=l_name
            )
    print(f"Verified {len(lecturers)} Lecturers.")

    # 4. CREATE GROUPS (Bulletproof)
    groups = ['ARTISAN', 'CERT', 'DIP', 'S&G', 'DBM', 'DHRM', 'CHRM', 'CBM', 'CISM', 'DSS', 'CONTINUING', 'NEW']
    for g_name in groups:
        if not Group.objects.filter(name=g_name, department=dept).exists():
            Group.objects.create(name=g_name, department=dept, student_count=30)
    print(f"Verified {len(groups)} Student Groups.")

    # 5. CREATE UNITS (Bulletproof)
    units = [
        'Labour Law', 'Legal Aspects in Nutrition', 'Legal Aspects in Social Work', 
        'Commercial & Admin Law', 'Business Law', 'Labour Economics', 'Business Economics', 'Economics',
        'Theory & Practice of HRM', 'HR Records', 'Foundations of HRM', 'HR Development', 'Human Resource Mgt',
        'Fundamentals of Mgt', 'Org Theory and Behaviour', 'Project & Contract Mgt', 'PPM',
        'Book Keeping', 'Financial Accounting', 'Business Finance', 'Managerial Acc', 'Cost Accounting',
        'Consumer Behaviour', 'Marketing Communication', 'Principles of Mkting', 'Practice of Selling', 
        'Human & Public Relations', 'Public Relations', 'Warehousing Operations', 'Supplies Mgt', 
        'Purchasing Mgt', 'Supply & Transport', 'International Purchasing', 'Public Procurement',
        'Shorthand I', 'Shorthand II', 'Shorthand III', 'Office Admin', 'Office Procedures I', 
        'Office Procedures II', 'Secretarial Duties', 'Clerical Duties', 'Business Organisation', 
        'Commerce I', 'Commerce II', 'Maths', 'Business Calculations & Statistics', 'QT/QM', 
        'General Studies', 'Comm Skills', 'Science', 'Entrepreneurship', 'Life Skills', 
        'ICT 1', 'ICT 2', 'ICT 3', 'Computer Studies', 'CDP I', 'CDP II', 'CDP III'
    ]
    for u_name in units:
        if not Unit.objects.filter(name=u_name, department=dept).exists():
            dummy_code = u_name[:3].upper().strip() + "102"
            Unit.objects.create(name=u_name, department=dept, code=dummy_code)
    print(f"Verified {len(units)} Units.")

    print("✅ School of Business Education Seed Complete!")

if __name__ == '__main__':
    seed_business_department()