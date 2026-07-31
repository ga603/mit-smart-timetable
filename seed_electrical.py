import os
import django

# Set up the Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings') 
django.setup()

from institutions.models import Department, Unit

def seed_electrical_units():
    print("⚡ Starting Electrical Engineering Units Seed...")

    # 1. GET EXISTING DEPARTMENT
    dept_name = 'Electrical Engineering'
    dept = Department.objects.filter(name__iexact=dept_name).first()
    
    if not dept:
        dept = Department.objects.create(name=dept_name)
        print(f"Created Department: {dept.name}")
    else:
        print(f"Linked to existing Department: {dept.name}")

    # 2. ALL EXTRACTED UNITS
    units = [
        'Analogue Electronics 1', 'Analogue Electronics 2', 'Auto Electric', 
        'Basic Electronics', 'Building & Protection', 'Circuit Analysis', 
        'Communication System', 'Control Systems', 'Digital Electronics', 
        'Electrical Installation', 'Electrical Principles', 
        'Electrical Transmission & Distribution', 'Electronics', 'EMFD', 'EMFT', 
        'Industrial Measurement', 'Install Conduit Systems', 
        'Install PVC Sheathed Cable System', 'Install Trunking System', 
        'Instrumentation for Mechanical Eng', 'Machines & Control', 
        'Machines & Utilization', 'Microcontroller Technology', 'Microelectronics', 
        'Microprocessor', 'Networking & Data Communication', 'PLCs', 
        'Power Electronics', 'Power Gen. & Transmission', 'Solar Technology', 
        'Telecomm Principles', 'Applied Geometry', 'Applied Science', 
        'Eng Drawing I', 'Eng Drawing II', 'Eng Maths 1', 'Eng Maths 2', 
        'Maths', 'Mechanical Science', 'Physical Science', 'Science', 
        'Technical Drawing', 'Material Processes & Workshop Tech', 
        'Trade Practice', 'Trade Theory', 'Comm. Skills', 'EP', 
        'Estimation and Tendering', 'General Studies', 'ICT', 'IOM', 
        'Life Skills', 'WOM'
    ]
    
    added_count = 0
    current_code = 337  # Your requested starting number
    
    for u_name in units:
        # Check if the unit already exists in THIS department to prevent duplicates
        if not Unit.objects.filter(name=u_name, department=dept).exists():
            
            # Bulletproof check: Ensure this specific code number isn't taken by ANY unit globally
            while Unit.objects.filter(code=str(current_code)).exists():
                current_code += 1
                
            # Create the unit with the verified safe code
            Unit.objects.create(name=u_name, department=dept, code=str(current_code))
            added_count += 1
            current_code += 1 # Increment for the next loop
            
    print(f"✅ Successfully added {added_count} new units to {dept.name}!")
    print(f"Total units checked: {len(units)}")

if __name__ == '__main__':
    seed_electrical_units()