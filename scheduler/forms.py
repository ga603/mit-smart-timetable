from django import forms
from .models import Timetable
from institutions.models import Group, Unit


class TimetableForm(forms.ModelForm):
    class Meta:
        model = Timetable
        # 1. 'room' added for manual HOD allocation. 
        # 2. 'semester' and 'year' removed to prepare for global selection.
        fields = [
            'unit', 'lecturer', 'invigilator', 'class_group', 'room',
            'day', 'start_time', 'end_time', 'student_count', 'is_exam', 'exam_date'
        ]
        
        widgets = {
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'lecturer': forms.Select(attrs={'class': 'form-select'}),
            'invigilator': forms.Select(attrs={'class': 'form-select'}),
            'class_group': forms.Select(attrs={'class': 'form-select'}),
            'room': forms.Select(attrs={'class': 'form-select'}),  # Added room widget
            'day': forms.Select(attrs={'class': 'form-select'}),
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'student_count': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 40'}),
            'is_exam': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'exam_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }
        
        # 3. This changes the display names on the form automatically
        labels = {
            'lecturer': 'Trainer',
            'room': 'Venue',
            'class_group': 'Group'
        }

    def __init__(self, *args, **kwargs):
        dept_name = kwargs.pop('dept_name', None)
        super().__init__(*args, **kwargs)
        
        # 1. Make lecturer and invigilator optional at the form level
        self.fields['lecturer'].required = False
        if 'invigilator' in self.fields:
            self.fields['invigilator'].required = False
        
        # 2. Filter the dropdowns based on department
        if dept_name:
            self.fields['unit'].queryset = self.fields['unit'].queryset.filter(
                department__name=dept_name
            )
            if 'class_group' in self.fields:
                self.fields['class_group'].queryset = self.fields['class_group'].queryset.filter(
                    department__name=dept_name
                )

    def clean(self):
        cleaned_data = super().clean()
        
        # Ensure we have a boolean value for is_exam, defaulting to False if missing
        is_exam = cleaned_data.get('is_exam', False)
        exam_date = cleaned_data.get('exam_date')
        lecturer = cleaned_data.get('lecturer')
        invigilator = cleaned_data.get('invigilator')
        room = cleaned_data.get('room')
        class_group = cleaned_data.get('class_group')
        unit = cleaned_data.get('unit') 
        day = cleaned_data.get('day')
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        # --- MODE ENFORCEMENT ---
        if not is_exam and not lecturer:
            self.add_error('lecturer', 'Regular scheduled classes require a trainer/lecturer.')

        if is_exam and not exam_date:
            self.add_error('exam_date', "An exact date is required when scheduling an exam.")
            
        if is_exam and not invigilator:
            self.add_error('invigilator', 'Exams require an invigilator.')

        if day and start_time and end_time:
            if start_time >= end_time:
                raise forms.ValidationError("Start time must be before the end time.")
            
            # Helper variable to check if the unit names match (ignoring case and spaces)
            unit_clean_name = ""
            if unit:
                unit_clean_name = unit.name.strip().lower()

            # --- 1. Check for Lecturer Collision (Normal Classes) ---
            if lecturer:
                lecturer_conflicts = Timetable.objects.filter(
                    lecturer=lecturer, 
                    day=day, 
                    start_time__lt=end_time, 
                    end_time__gt=start_time,
                    is_exam=is_exam  
                )
                if self.instance and self.instance.pk:
                    lecturer_conflicts = lecturer_conflicts.exclude(pk=self.instance.pk)

                for conflict in lecturer_conflicts:
                    unit_name_match = False
                    if conflict.unit and unit:
                        conflict_clean_name = conflict.unit.name.strip().lower()
                        unit_name_match = (conflict_clean_name == unit_clean_name)

                    if conflict.unit == unit or unit_name_match:
                        if conflict.room:
                            if room and room != conflict.room:
                                self.add_error('room', f"Joint class rule: Room must be '{conflict.room}' to match the other group taught by {lecturer}.")
                            else:
                                cleaned_data['room'] = conflict.room
                                room = conflict.room  
                    else:
                        try:
                            dept_name = conflict.unit.department.name
                        except AttributeError:
                            dept_name = "another department"
                            
                        raise forms.ValidationError(
                            f"COLLISION: {lecturer} is already scheduled in {dept_name} during this time. To create a joint class, the Unit Name and Times must match."
                        )

            # --- 2. Check for Room Collision (Normal Classes Only) ---
            if room and not is_exam:
                room_conflicts = Timetable.objects.filter(
                    room=room, 
                    day=day, 
                    start_time__lt=end_time, 
                    end_time__gt=start_time,
                    is_exam=False 
                )
                if self.instance and self.instance.pk:
                    room_conflicts = room_conflicts.exclude(pk=self.instance.pk)

                for conflict in room_conflicts:
                    unit_name_match = False
                    if conflict.unit and unit:
                        conflict_clean_name = conflict.unit.name.strip().lower()
                        unit_name_match = (conflict_clean_name == unit_clean_name)

                    is_combined_class = False
                    if lecturer and conflict.lecturer == lecturer:
                        is_combined_class = (conflict.unit == unit or unit_name_match)
                    
                    if not is_combined_class:
                        try:
                            dept_name = conflict.unit.department.name
                        except AttributeError:
                            dept_name = "another department"
                            
                        raise forms.ValidationError(
                            f"COLLISION: Room {room} is already booked by {dept_name} for a different class during this time."
                        )

            # --- 3. Check for Group Collision (Normal Classes Only) ---
            if class_group and not is_exam:
                group_conflict = Timetable.objects.filter(
                    class_group=class_group, 
                    day=day, 
                    start_time__lt=end_time, 
                    end_time__gt=start_time,
                    is_exam=is_exam  
                )
                if self.instance and self.instance.pk:
                    group_conflict = group_conflict.exclude(pk=self.instance.pk)

                if group_conflict.exists():
                    conflict = group_conflict.first()
                    try:
                        dept_name = conflict.unit.department.name
                    except AttributeError:
                        dept_name = "another department"
                        
                    raise forms.ValidationError(
                        f"COLLISION: Group {class_group} is already scheduled in {dept_name} during this time."
                    )
            
            # --- 4. Check for Invigilator Collision (Exams Only) ---
            if invigilator and is_exam:
                invigilator_conflicts = Timetable.objects.filter(
                    invigilator=invigilator, 
                    day=day, 
                    start_time__lt=end_time, 
                    end_time__gt=start_time,
                    is_exam=True 
                )
                if self.instance and self.instance.pk:
                    invigilator_conflicts = invigilator_conflicts.exclude(pk=self.instance.pk)

                for conflict in invigilator_conflicts:
                    unit_name_match = False
                    if conflict.unit and unit:
                        conflict_clean_name = conflict.unit.name.strip().lower()
                        unit_name_match = (conflict_clean_name == unit_clean_name)

                    if conflict.unit == unit or unit_name_match:
                        # JOINT EXAM RULE
                        if conflict.room:
                            if room and room != conflict.room:
                                self.add_error('room', f"Joint exam rule: Room must be '{conflict.room}' to match the other group invigilated by {invigilator}.")
                            else:
                                cleaned_data['room'] = conflict.room
                                room = conflict.room
                    else:
                        # DIFFERENT EXAM UNITS
                        if room and conflict.room == room:
                            pass 
                        else:
                            try:
                                dept_name = conflict.unit.department.name
                            except AttributeError:
                                dept_name = "another department"
                                
                            raise forms.ValidationError(
                                f"COLLISION: {invigilator} is already invigilating an exam in {dept_name} during this time. To oversee multiple units, they must be assigned to the exact same room."
                            )

        return cleaned_data