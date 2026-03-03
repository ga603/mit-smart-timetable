import io
import qrcode
import base64
from io import BytesIO
from datetime import datetime, date

from django.db.models import Q, Case, When, Value, IntegerField
from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, HttpResponse
from django.contrib import messages
from django.core.mail import send_mail, EmailMessage
from django.template.loader import get_template, render_to_string
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User

from xhtml2pdf import pisa
from .models import Timetable
from .forms import TimetableForm

# --- Global Group Map for Cross-Logic Filtering ---
GROUP_MAP = {
    'Engineering': ['AEE', 'DEE', 'CEE', 'AAE', 'DCE'],
    'Computing': ['CIT', 'DIT', 'DCS', 'ICDL'],
    'Health': ['DLS', 'DAN', 'Analytical'],
    'Business': ['DBM', 'DHRM', 'DMM', 'SBM'],
    'Social': ['DSW', 'DCD', 'CHW'],
    'Hospitality': ['DHM', 'DCAM', 'DFB'],
    'Accounts': ['ATD', 'CPA', 'DACC'],
    'Information': ['DLIS', 'CLIS'],
    'Counselling': ['DCP', 'CCP'],
    'Architecture': ['DBT', 'DQS'],
    'Beauty': ['DHBT', 'CHBT'],
    'Fashion': ['DFAD', 'CFAD'],
    'Media': ['DJMC', 'CJMC'],
}

# --- Helper functions ---
def is_timetable_staff(user):
    return user.is_staff

def get_day_order():
    return Case(
        When(day='MON', then=Value(1)), When(day='TUE', then=Value(2)),
        When(day='WED', then=Value(3)), When(day='THU', then=Value(4)),
        When(day='FRI', then=Value(5)), output_field=IntegerField()
    )

# --- Public Views ---

def landing_page(request):
    return render(request, 'scheduler/home.html')

def student_portal(request):
    query = request.GET.get('group_name', '')
    schedules = []
    if query:
        schedules = Timetable.objects.filter(class_group__icontains=query).annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
    return render(request, 'scheduler/student_portal.html', {'schedules': schedules, 'query': query})

def export_student_pdf(request, group_name):
    schedules = Timetable.objects.filter(class_group__icontains=group_name).annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
    context = {'schedules': schedules, 'group_name': group_name, 'student_mode': True}
    template = get_template('scheduler/timetable_pdf.html')
    html = template.render(context)
    result = io.BytesIO()
    pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    result.seek(0)
    return FileResponse(result, as_attachment=True, filename=f"MIT_Timetable_{group_name}.pdf")

# --- Staff Hub & Workspace Views ---

@login_required
def dashboard(request):
    schedules = Timetable.objects.all().annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
    return render(request, 'scheduler/index.html', {'schedules': schedules})

@login_required
@user_passes_test(is_timetable_staff)
def school_detail(request, school_name):
    query = request.GET.get('q')
    day_filter = request.GET.get('day')
    
    prefixes = GROUP_MAP.get(school_name, [school_name])
    q_filter = Q()
    for prefix in prefixes:
        q_filter |= Q(class_group__icontains=prefix)
    
    schedules = Timetable.objects.filter(q_filter)
    
    if query:
        schedules = schedules.filter(
            Q(unit__name__icontains=query) | Q(lecturer__username__icontains=query)
        )
    if day_filter:
        schedules = schedules.filter(day=day_filter)

    schedules = schedules.annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
    return render(request, 'scheduler/school_workspace.html', {'school_name': school_name, 'schedules': schedules})

@login_required
@user_passes_test(is_timetable_staff)
def add_timetable_entry(request):
    dept = request.GET.get('dept')
    if request.method == 'POST':
        form = TimetableForm(request.POST)
        if form.is_valid():
            new_entry = form.save()
            messages.success(request, f"Entry added to {new_entry.class_group} successfully!")
            return redirect('school_detail', school_name=dept) if dept else redirect('dashboard')
    else:
        initial = {'class_group': GROUP_MAP.get(dept, [None])[0]} if dept else {}
        form = TimetableForm(initial=initial)
    return render(request, 'scheduler/add_entry.html', {'form': form, 'school_context': dept})

@login_required
@user_passes_test(is_timetable_staff)
def edit_timetable_entry(request, pk):
    entry = get_object_or_404(Timetable, pk=pk)
    # Capture 'dept' from the URL so we know which workspace to return to
    dept = request.GET.get('dept') 
    
    if request.method == 'POST':
        form = TimetableForm(request.POST, instance=entry)
        if form.is_valid():
            form.save()
            messages.success(request, "Changes saved successfully!")
            # Redirect back to the specific school workspace
            if dept:
                return redirect('school_detail', school_name=dept)
            return redirect('dashboard')
    else:
        form = TimetableForm(instance=entry)
        
    return render(request, 'scheduler/add_entry.html', {
        'form': form, 
        'edit_mode': True, 
        'school_context': dept
    })

@login_required
@user_passes_test(is_timetable_staff)
def delete_timetable_entry(request, pk):
    entry = get_object_or_404(Timetable, pk=pk)
    dept = request.GET.get('dept')
    if request.method == 'POST':
        entry.delete()
        messages.warning(request, "Entry deleted.")
        # If we have a department context, go back there 
        if dept:
            return redirect('school_detail', school_name=dept)
        return redirect('dashboard')
    return render(request, 'scheduler/confirm_delete.html', {'entry': entry, 'school_name': dept})
# --- Export & Email Logic ---

def export_timetable_pdf(request):
    query = request.GET.get('q', '')
    day_filter = request.GET.get('day')
    
    prefixes = GROUP_MAP.get(query, [query])
    q_filter = Q()
    for p in prefixes:
        q_filter |= Q(class_group__icontains=p)
    
    if query not in GROUP_MAP:
        q_filter |= Q(lecturer__username__icontains=query) | Q(unit__name__icontains=query)

    schedules = Timetable.objects.filter(q_filter)
    if day_filter:
        schedules = schedules.filter(day=day_filter)
        
    schedules = schedules.annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')

    portal_url = request.build_absolute_uri('/student-portal/')
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(portal_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    qr_base64 = base64.b64encode(buffer.getvalue()).decode()
    
    template = get_template('scheduler/timetable_pdf.html')
    html = template.render({'schedules': schedules, 'qr_code': qr_base64, 'school_name': query})
    result = io.BytesIO()
    pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    result.seek(0)
    return FileResponse(result, as_attachment=True, filename=f"MIT_Timetable_{query or 'Full'}.pdf")

@login_required
@user_passes_test(is_timetable_staff)
def bulk_send_timetables(request):
    """Institute-wide bulk email for all lecturers."""
    tutor_ids = Timetable.objects.values_list('lecturer', flat=True).distinct()
    return _send_personalized_emails(request, tutor_ids, "Institute Wide")

@login_required
@user_passes_test(is_timetable_staff)
def school_bulk_send(request, school_name):
    prefixes = GROUP_MAP.get(school_name, [school_name])
    q_filter = Q()
    for p in prefixes:
        q_filter |= Q(class_group__icontains=p)
        
    tutor_ids = Timetable.objects.filter(q_filter).values_list('lecturer', flat=True).distinct()
    return _send_personalized_emails(request, tutor_ids, school_name)

def _send_personalized_emails(request, tutor_ids, context_name):
    count = 0
    today = date.today()
    for lec_id in tutor_ids:
        tutor = User.objects.get(id=lec_id)
        if tutor.email:
            tutor_schedules = Timetable.objects.filter(lecturer=tutor).annotate(day_sort=get_day_order()).order_by('day_sort', 'start_time')
            lec_sum = {tutor.username: sum((datetime.combine(today, s.end_time) - datetime.combine(today, s.start_time)).total_seconds() / 3600 for s in tutor_schedules)}
            html = render_to_string('scheduler/timetable_pdf.html', {'schedules': tutor_schedules, 'lecturer_totals': lec_sum})
            pdf_io = io.BytesIO()
            pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), pdf_io)
            email = EmailMessage(f"MIT Timetable: {context_name}", "Personalized schedule attached.", 'gachiej585@gmail.com', [tutor.email])
            email.attach(f'Timetable_{tutor.username}.pdf', pdf_io.getvalue(), 'application/pdf')
            try:
                email.send()
                count += 1
            except: continue
    messages.success(request, f"Emailed {count} tutors in {context_name}.")
    # Redirecting back to the school workspace if a specific school was targeted
    if context_name != "Institute Wide":
        return redirect('school_detail', school_name=context_name)
    return redirect('dashboard')

@user_passes_test(lambda u: u.is_superuser)
def system_health_check(request):
    try:
        send_mail('Health Check', 'Connected.', 'gachiej585@gmail.com', ['gachiej585@gmail.com'])
        return HttpResponse("<h1>✅ Healthy</h1>")
    except Exception as e:
        return HttpResponse(f"<h1>❌ Issue</h1><p>{str(e)}</p>")