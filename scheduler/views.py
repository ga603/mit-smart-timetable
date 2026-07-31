import io
import urllib.parse
from datetime import datetime, date
from io import BytesIO

# Django Core & DB
from django.db.models import Q, Case, When, Value, IntegerField, Sum, F, ExpressionWrapper, fields
from django.db import IntegrityError
from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, HttpResponse
from django.contrib import messages
from django.core.mail import EmailMultiAlternatives 
from django.template.loader import get_template, render_to_string
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, redirect, render

# Third-party Apps
from xhtml2pdf import pisa  

# Local Apps & Models
from institutions.models import Department, Unit, Room
from .models import Timetable
from .forms import TimetableForm

# --- Helpers ---
def is_timetable_staff(user):
    return user.is_staff

def get_day_order():
    return Case(
        When(day='MON', then=Value(1)), When(day='TUE', then=Value(2)),
        When(day='WED', then=Value(3)), When(day='THU', then=Value(4)),
        When(day='FRI', then=Value(5)), output_field=IntegerField()
    )


# --- Global Settings ---
GROUP_MAP = {
    'School of Engineering': ['AEE', 'DEE', 'CEE'],
    'Electrical Engineering': ['DEE', 'CEE', 'AEE'],     
    'Mechanical Engineering': ['DME', 'CME', 'AME'],
    'Computing & IT': ['CIT', 'DIT', 'DCS'],
    'Business Education': ['DBM', 'DHRM'],
    'Social Work & Health': ['DSW', 'DCD'],
    'Hospitality & Tourism': ['DHM', 'DCAM'],
    'Applied & Health Sciences': ['DLS', 'DAN'], 
    'Accounts & Finance': ['ATD', 'CPA'],
    'Information Science': ['DLIS', 'CLIS'],
    'Counselling & Psychology': ['DCP', 'CCP'],
    'Architecture & Building': ['DBT', 'DQS'],
    'Hairdressing & Beauty': ['DHBT'],
    'Fashion & Design': ['DFAD'],
    'Media & Journalism': ['DJMC'],
}


# --- Public Views ---
def landing_page(request):
    return render(request, 'scheduler/home.html')

def student_portal(request):
    query = request.GET.get('group_name', '')
    lessons, exams = [], []
    if query:
        # Fetching master schedule for this group (No semester filter)
        all_schedules = Timetable.objects.filter(
            class_group__name__icontains=query.strip()
        ).annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
        
        lessons = [s for s in all_schedules if not s.is_exam]
        exams = [s for s in all_schedules if s.is_exam]
            
    return render(request, 'scheduler/student_portal.html', {'lessons': lessons, 'exams': exams, 'query': query})

# --- Workspace & CRUD ---
@login_required
def dashboard(request):
    # 1. Handle the session dropdown update
    if request.method == 'POST':
        semester = request.POST.get('semester')
        year = request.POST.get('year')
        if semester and year:
            request.session['global_semester'] = semester
            request.session['global_year'] = year
            return redirect('dashboard')

    # 2. Retrieve current session for display
    global_semester = request.session.get('global_semester', 'MAY-AUG')
    global_year = request.session.get('global_year', '2026')

    # 3. Fetch departments for the UI
    departments = Department.objects.all()

    # 4. Fetch ALL timetable entries (Continuous Master Schedule)
    all_entries = Timetable.objects.all()

    context = {
        'departments': departments,  # <-- Added: Your updated template is likely looking for this!
        'schools': departments,      # <-- Fallback: Just in case parts of your template still use 'schools'
        'all_entries': all_entries,
        'global_semester': global_semester,
        'global_year': global_year,
    }
    return render(request, 'scheduler/index.html', context)

@login_required
def school_detail(request, school_name):
    # 1. Clean the URL encoding
    clean_name = urllib.parse.unquote(school_name)
    
    # 2. Fetch the requested department
    school = get_object_or_404(Department, name=clean_name)
    
    # 3. Retrieve current session context
    global_semester = request.session.get('global_semester', 'MAY-AUG')
    global_year = request.session.get('global_year', '2026')

    q_filter = Q(unit__department=school)
    prefixes = GROUP_MAP.get(clean_name, [])
    
    for prefix in prefixes:
        q_filter |= Q(class_group__name__icontains=prefix)
    
    entries = Timetable.objects.filter(q_filter).distinct()

    # 5. Handle the search bar
    query = request.GET.get('q')
    if query:
        entries = entries.filter(
            # Now searching the lecturer's username and first name specifically
            Q(lecturer__username__icontains=query) | 
            Q(lecturer__first_name__icontains=query) | 
            Q(unit__name__icontains=query)
        )
    
    # 6. Handle the "All Days" dropdown filter
    day_query = request.GET.get('day')
    if day_query and day_query != 'All Days':
        entries = entries.filter(day=day_query)

    # 7. Sort correctly by Day (Monday -> Friday) and then by Time
    entries = entries.annotate(
        day_order=Case(
            When(day='MON', then=Value(1)),
            When(day='TUE', then=Value(2)),
            When(day='WED', then=Value(3)),
            When(day='THU', then=Value(4)),
            When(day='FRI', then=Value(5)),
            When(day='SAT', then=Value(6)),
            When(day='SUN', then=Value(7)),
            default=Value(8),
            output_field=IntegerField(),
        )
    ).order_by('day_order', 'start_time')

    context = {
        'department': school,  
        'school': school, 
        'school_name': school.name, 
        'schedules': entries,
        'global_semester': global_semester,
        'global_year': global_year,
    }
    return render(request, 'scheduler/school_workspace.html', context)

@login_required
def add_timetable_entry(request):
    raw_dept = request.GET.get('dept', '')
    dept_name = urllib.parse.unquote(raw_dept)
    
    # Normalize dept_name (prefer decoded value, fallback to raw param)
    if not dept_name:
        dept_name = request.GET.get('dept')

    entry = None

    if request.method == 'POST':
        form = TimetableForm(request.POST, instance=entry, dept_name=dept_name)
        if form.is_valid():
            try:
                saved = form.save(commit=False)
                # Preserve session tagging if present
                saved.semester = request.session.get('global_semester', saved.semester or 'MAY-AUG')
                saved.year = request.session.get('global_year', saved.year or date.today().year)
                saved.save()
                messages.success(request, "Entry added successfully!")
                target = dept_name or (saved.unit.department.name if getattr(saved, 'unit', None) else None)
                return redirect('school_detail', school_name=urllib.parse.quote(target))
            except IntegrityError as e:
                messages.error(request, f"Database constraint error: Details: {e}")
        else:
            # ADD THIS LINE TO CATCH THE CULPRIT:
            print("🚨 HIDDEN FORM ERRORS:", form.errors)
    else:
        form = TimetableForm(instance=entry, dept_name=dept_name)

    return render(request, 'scheduler/add_entry.html', {'form': form, 'school_context': dept_name})

@login_required
def edit_timetable_entry(request, pk):
    entry = get_object_or_404(Timetable, pk=pk)
    
    # 1. Catch the department parameter from the URL
    dept_name = request.GET.get('dept')
    
    if request.method == 'POST':
        # Pass dept_name here
        form = TimetableForm(request.POST, instance=entry, dept_name=dept_name)
        if form.is_valid():
            try:
                updated = form.save(commit=False)
                # Preserve session tagging
                updated.semester = request.session.get('global_semester', updated.semester or 'MAY-AUG')
                updated.year = request.session.get('global_year', updated.year or date.today().year)
                updated.save()
                messages.success(request, "Entry updated successfully!")
                target = dept_name or updated.unit.department.name
                return redirect('school_detail', school_name=urllib.parse.quote(target))
            except IntegrityError as e:
                messages.error(request, f"Database constraint error: Details: {e}")
        else:
            for error in form.non_field_errors():
                messages.error(request, error)
            for field, errors in form.errors.items():
                if field != '__all__':
                    for error in errors:
                        clean_field_name = field.replace('_', ' ').title()
                        messages.error(request, f"{clean_field_name}: {error}")
    else:
        # And pass dept_name here
        form = TimetableForm(instance=entry, dept_name=dept_name)
        
    return render(request, 'scheduler/edit_entry.html', {
        'form': form, 
        'entry': entry,
        'dept': dept_name
    })

@login_required
@user_passes_test(is_timetable_staff)
def delete_timetable_entry(request, pk):
    entry = get_object_or_404(Timetable, pk=pk)
    dept_name = request.GET.get('dept', 'School of Engineering')
    
    if request.method == 'POST':
        entry.delete()
        messages.warning(request, "Entry deleted.")
        return redirect('school_detail', school_name=dept_name)
    return render(request, 'scheduler/confirm_delete.html', {'entry': entry, 'school_name': dept_name})


# --- Automation & Messaging ---

@login_required
@user_passes_test(is_timetable_staff)
def auto_generate_view(request):
    is_exam = 'exam' in request.GET 
    dept = request.GET.get('dept', 'School of Engineering')
    
    success_count = 0
    # Auto-allocate applied to all pending master schedule slots
    pending_slots = Timetable.objects.filter(
        unit__department__name__iexact=dept,
        room__isnull=True, 
        is_exam=is_exam, 
    )
    
    for slot in pending_slots:
        # Assumes generate_automated_schedule is defined elsewhere in your project
        # success, message = generate_automated_schedule(slot.id)
        # if success: success_count += 1
        pass
        
    if success_count > 0:
        messages.success(request, f"Successfully allocated {success_count} venues!")
    else:
        messages.warning(request, "No available venues found.")
    return redirect('school_detail', school_name=dept)


@login_required
@user_passes_test(is_timetable_staff)
def school_bulk_send(request, school_name):
    decoded_name = urllib.parse.unquote(school_name)
    
    # Send the active master schedule for this department
    schedules = Timetable.objects.filter(
        unit__department__name__iexact=decoded_name,
        room__isnull=False,
        is_exam=False,
    ).select_related('unit', 'room', 'lecturer').annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')

    if not schedules.exists():
        messages.warning(request, "No schedule data found to send.")
        return redirect('school_detail', school_name=decoded_name)

    lecturers_to_notify = {}
    for entry in schedules:
        email = entry.lecturer.email
        if email:
            if email not in lecturers_to_notify: lecturers_to_notify[email] = []
            lecturers_to_notify[email].append(entry)

    for email, slots in lecturers_to_notify.items():
        lecturer = slots[0].lecturer
        lecturer_name = lecturer.get_full_name() or lecturer.username
        
        context = {'lecturer_name': lecturer_name, 'school_name': decoded_name, 'slots': slots}
        html_message = render_to_string('scheduler/emails/staff_notification.html', context)

        template = get_template('scheduler/timetable_pdf.html')
        pdf_html = template.render({
            'schedules': slots, 
            'display_title': f"Master Schedule: {lecturer_name}",
            'current_date': datetime.now()
        })
        pdf_file = io.BytesIO()
        pisa.pisaDocument(io.BytesIO(pdf_html.encode("UTF-8")), pdf_file)
        
        email_obj = EmailMultiAlternatives(
            subject=f"Official Teaching Schedule: {decoded_name} [Sent: {datetime.now().strftime('%H:%M:%S')}]",
            body=f"Dear {lecturer_name},\n\nPlease find attached your finalized teaching schedule for {decoded_name}.\n\nRegards,\nDeputy Director (Academics)",
            from_email='gachiej585@gmail.com',
            to=[email],
        )
        email_obj.attach_alternative(html_message, "text/html")
        email_obj.attach(f"Schedule_{lecturer.username}.pdf", pdf_file.getvalue(), "application/pdf")
        email_obj.send(fail_silently=True)

    messages.success(request, f"Personalized master schedules and PDFs sent for {decoded_name}.")
    return redirect('school_detail', school_name=school_name)


@login_required
@user_passes_test(is_timetable_staff)
def send_exam_notifications(request, school_name):
    decoded_name = urllib.parse.unquote(school_name)
    
    # Grab context for email labels
    active_semester = request.session.get('global_semester', 'MAY-AUG')
    active_year = request.session.get('global_year', date.today().year)

    exams = Timetable.objects.filter(
        unit__department__name__iexact=decoded_name,
        is_exam=True,
        invigilator__isnull=False,
    ).select_related('unit', 'room', 'invigilator__user') 

    if not exams.exists():
        messages.warning(request, "No exam schedules found.")
        return redirect('school_detail', school_name=decoded_name)

    invigilator_map = {}
    for entry in exams:
        email = entry.invigilator.user.email 
        if email:
            if email not in invigilator_map: invigilator_map[email] = []
            invigilator_map[email].append(entry)

    for email, staff_exams in invigilator_map.items():
        staff_user = staff_exams[0].invigilator.user
        staff_name = staff_user.get_full_name() or staff_user.username
        
        context = {'staff_name': staff_name, 'school_name': decoded_name, 'exams': staff_exams}
        html_message = render_to_string('scheduler/emails/exam_notification.html', context)

        template = get_template('scheduler/invigilation_pdf.html')
        pdf_html = template.render({
            'exams': staff_exams, 
            'department_name': f"{decoded_name} ({active_semester} {active_year})", 
            'current_date': datetime.now()
        })
        pdf_file = io.BytesIO()
        pisa.pisaDocument(io.BytesIO(pdf_html.encode("UTF-8")), pdf_file)

        email_obj = EmailMultiAlternatives(
            subject=f"OFFICIAL: Exam Invigilation Appointment - {decoded_name} [Sent: {datetime.now().strftime('%H:%M:%S')}]",
            body=f"Dear {staff_name},\n\nPlease find attached your official exam invigilation schedule.\n\nRegards,\nExamination Office",
            from_email='gachiej585@gmail.com',
            to=[email],
        )
        email_obj.attach_alternative(html_message, "text/html")
        email_obj.attach(f"Invigilation_List_{staff_user.username}.pdf", pdf_file.getvalue(), "application/pdf")
        email_obj.send(fail_silently=True)

    messages.success(request, f"Exam invitations with PDFs sent to {len(invigilator_map)} invigilators.")
    return redirect('school_detail', school_name=school_name)


# --- PDF Exports ---
@login_required
@user_passes_test(is_timetable_staff)
def bulk_send_timetables(request):
    messages.info(request, "Global bulk send feature is currently restricted to departmental levels.")
    return redirect('dashboard')

def export_invigilation_pdf(request):
    # Retrieve session data strictly for Title Labels
    active_semester = request.session.get('global_semester', 'MAY-AUG')
    active_year = request.session.get('global_year', date.today().year)

    # Filter Master Exams (No year/semester filter)
    exams = (Timetable.objects.filter(
                is_exam=True, 
                room__isnull=False, 
             ).select_related('unit', 'room', 'invigilator__user')
             .annotate(day_sort=get_day_order())
             .order_by('day_sort', 'start_time'))
             
    if not exams.exists():
         return HttpResponse("No exam data found to export.")
    
    for exam in exams:
        exam.school_name = "Other"
        for school, prefixes in GROUP_MAP.items():
            if any(p in exam.class_group.name for p in prefixes):
                exam.school_name = school
                break
                
    template = get_template('scheduler/invigilation_pdf.html')
    
    context = {
        'exams': exams, 
        'department_name': f"Master Invigilation List - MIT ({active_semester} {active_year})", 
        'current_date': datetime.now()
    }
    
    html = template.render(context)
    result = io.BytesIO()
    pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    result.seek(0)
    
    return FileResponse(result, as_attachment=True, filename=f"MIT_Master_Invigilation_{active_year}.pdf")

def export_master_timetable_pdf(request):
    # Retrieve session data strictly for Title Labels
    active_semester = request.session.get('global_semester', 'MAY-AUG')
    active_year = request.session.get('global_year', date.today().year)

    # Master Schedule (No year/semester filter)
    all_schedules = (Timetable.objects.filter(
                        is_exam=False, 
                        room__isnull=False, 
                    ).select_related('unit__department', 'room', 'lecturer')
                    .annotate(day_sort=get_day_order())
                    .order_by('day_sort', 'start_time'))
    
    if not all_schedules.exists():
         return HttpResponse("No timetable data found to export.")

    template = get_template('scheduler/timetable_pdf.html')
    context = {
        'schedules': all_schedules,
        'display_title': f"MIT COMPREHENSIVE MASTER TIMETABLE ({active_semester} {active_year})",
        'master_mode': True, 
        'current_date': datetime.now(),
        'department_name': "All Departments Combined"
    }
    
    html = template.render(context)
    result = io.BytesIO()
    pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    result.seek(0)
    
    return FileResponse(result, as_attachment=True, filename=f"MIT_Master_Timetable_{active_year}.pdf")

def export_student_pdf(request, group_name):
    is_exam_only = request.GET.get('type') == 'exam'
    active_semester = request.session.get('global_semester', 'MAY-AUG')
    active_year = request.session.get('global_year', date.today().year)
    
    # Base Query (No year/semester filter)
    query_base = Timetable.objects.filter(class_group__name__icontains=group_name)
    
    if is_exam_only:
        schedules = query_base.filter(is_exam=True)
        title = f"EXAM SCHEDULE: {group_name} ({active_semester} {active_year})"
    else:
        schedules = query_base.filter(is_exam=False)
        title = f"CLASS TIMETABLE: {group_name} ({active_semester} {active_year})"
        
    schedules = schedules.annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
    
    if not schedules.exists():
        return HttpResponse("No schedule found for this group.")

    template = get_template('scheduler/timetable_pdf.html')
    html = template.render({
        'schedules': schedules, 
        'display_title': title, 
        'student_mode': True,
        'current_date': datetime.now()
    })
    
    result = io.BytesIO()
    pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    result.seek(0)
    
    return FileResponse(result, as_attachment=True, filename=f"{group_name}_Schedule.pdf")

def export_lecturer_pdf(request, lecturer_id):
    lecturer = get_object_or_404(User, pk=lecturer_id)
    active_semester = request.session.get('global_semester', 'MAY-AUG')
    active_year = request.session.get('global_year', date.today().year)

    # Lecturer Master Schedule
    schedules = Timetable.objects.filter(
        lecturer=lecturer
    ).annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
    
    if not schedules.exists():
         return HttpResponse("No schedule found for this lecturer.")

    template = get_template('scheduler/timetable_pdf.html')
    html = template.render({
        'schedules': schedules, 
        'display_title': f"OFFICIAL STAFF TIMETABLE: {lecturer.get_full_name() or lecturer.username} ({active_semester} {active_year})", 
        'staff_mode': True, 
        'department_name': "Machakos Institute of Technology",
        'current_date': datetime.now()
    })
    
    result = io.BytesIO()
    pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    result.seek(0)
    
    return FileResponse(result, as_attachment=True, filename=f"Staff_Timetable_{lecturer.username}.pdf")


# --- Conflicts Dashboard ---
@login_required
@user_passes_test(is_timetable_staff)
def conflicts_dashboard(request):
    active_semester = request.session.get('global_semester', 'MAY-AUG')
    active_year = request.session.get('global_year', date.today().year)

    # Verify ALL SLOTS across the entire master schedule
    all_slots = Timetable.objects.filter(
        room__isnull=False
    ).select_related('unit', 'room', 'class_group')
    
    conflicts = []

    for slot in all_slots:
        # Check overlaps disregarding year and semester since it's a unified schedule
        overlaps = Timetable.objects.filter(
            day=slot.day, 
            room=slot.room, 
            start_time__lt=slot.end_time, 
            end_time__gt=slot.start_time
        ).exclude(pk=slot.pk)

        if overlaps.exists():
            for overlap in overlaps:
                if slot.id < overlap.id:
                    is_joint_class = False
                    if slot.unit and overlap.unit:
                        if slot.unit.name.strip().lower() == overlap.unit.name.strip().lower():
                            is_joint_class = True
                    
                    if not is_joint_class:
                        conflicts.append({
                            'slot1': slot, 
                            'slot2': overlap, 
                            'room': slot.room.name, 
                            'time': f"{slot.start_time} - {slot.end_time}"
                        })

    context = {
        'conflicts': conflicts,
        'active_semester': active_semester,
        'active_year': active_year
    }

    return render(request, 'scheduler/conflicts_dashboard.html', context)

def export_timetable_pdf(request):
    query = request.GET.get('q', '')
    day_filter = request.GET.get('day')
    decoded_query = urllib.parse.unquote(query)
    
    active_semester = request.session.get('global_semester', 'MAY-AUG')
    active_year = request.session.get('global_year', date.today().year)
    
    lecturer = User.objects.filter(username__iexact=decoded_query).first()
    
    if lecturer:
        schedules = Timetable.objects.filter(lecturer=lecturer, is_exam=False)
        display_name = f"Lecturer: {lecturer.get_full_name() or lecturer.username} ({active_semester} {active_year})"
    else: 
        schedules = Timetable.objects.filter(unit__department__name__iexact=decoded_query, is_exam=False)
        display_name = f"Department: {decoded_query} ({active_semester} {active_year})"

        if not schedules.exists():
            prefixes = GROUP_MAP.get(decoded_query, [decoded_query])
            q_filter = Q()
            for p in prefixes:
                q_filter |= Q(class_group__name__icontains=p)
            schedules = Timetable.objects.filter(q_filter, is_exam=False)

    schedules = schedules.annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')

    if day_filter:
        schedules = schedules.filter(day=day_filter)
        
    template = get_template('scheduler/timetable_pdf.html')
    html = template.render({
        'schedules': schedules, 
        'display_title': display_name,
        'current_date': datetime.now()
    })
    
    result = io.BytesIO()
    pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    result.seek(0)
    
    return FileResponse(result, as_attachment=True, filename=f"{decoded_query}_Timetable.pdf")

@require_POST
def set_global_period(request):
    """Saves the selected semester and year to the global session."""
    semester = request.POST.get('semester')
    year = request.POST.get('year')
    
    if semester:
        request.session['global_semester'] = semester
    if year:
        request.session['global_year'] = int(year) 
        
    return redirect(request.META.get('HTTP_REFERER', 'index'))