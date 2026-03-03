from django import forms
from .models import Timetable
from django.contrib.auth.models import Group

class TimetableForm(forms.ModelForm):
    # Use ModelChoiceField to automatically "drop down" all available Groups
    class_group = forms.ModelChoiceField(
        queryset=Group.objects.all().order_by('name'),
        to_field_name="name",  # This ensures 'CEE 2' is saved as text, not an ID
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label="--------- Select Class Group ---------"
    )

    class Meta:
        model = Timetable
        fields = ['unit', 'class_group', 'lecturer', 'room', 'day', 'start_time', 'end_time']
        widgets = {
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control'}),
            'unit': forms.Select(attrs={'class': 'form-select'}),
            'lecturer': forms.Select(attrs={'class': 'form-select'}),
            'room': forms.Select(attrs={'class': 'form-select'}),
            'day': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Refresh the queryset every time the form loads to include newly added groups
        self.fields['class_group'].queryset = Group.objects.all().order_by('name')