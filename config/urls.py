from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from scheduler import views

urlpatterns = [
path('admin/', admin.site.urls),
path('', views.landing_page, name='home'),
path('dashboard/', views.dashboard, name='dashboard'),
path('student-portal/', views.student_portal, name='student_portal'),
path('login/', auth_views.LoginView.as_view(template_name='scheduler/login.html'), name='login'),
path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),
path('conflicts/', views.conflicts_dashboard, name='conflicts_dashboard'),


    
    # Workspace URLs
path('workspace/<str:school_name>/', views.school_detail, name='school_detail'),
path('add/', views.add_timetable_entry, name='add_entry'),
path('edit/<int:pk>/', views.edit_timetable_entry, name='edit_entry'),
path('delete/<int:pk>/', views.delete_timetable_entry, name='delete_entry'),
path('set-global-period/', views.set_global_period, name='set_global_period'),

    # Automation & Notification URLs
path('generate-rooms/', views.auto_generate_view, name='auto_generate'),
path('notify/<str:school_name>/', views.school_bulk_send, name='school_bulk_send'),
    
    # PDF Exports
path('export-pdf/', views.export_timetable_pdf, name='export_pdf'),
path('export-student-pdf/<str:group_name>/', views.export_student_pdf, name='export_student_pdf'),
path('export/lecturer/<int:lecturer_id>/', views.export_lecturer_pdf, name='export_lecturer_pdf'),
path('export/master-timetable/', views.export_master_timetable_pdf, name='export_master_timetable'),
path('export/master-invigilation/', views.export_invigilation_pdf, name='export_invigilation_pdf'),

    
    # Safety URL for the old bulk-send link
path('bulk-send/', views.bulk_send_timetables, name='bulk_send'),
path('send-exams/<str:school_name>/', views.send_exam_notifications, name='send_exam_notifications'),

]