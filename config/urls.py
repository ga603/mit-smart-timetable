from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from scheduler import views  # Importing views for cleaner path definitions

urlpatterns = [
    # Admin Panel & Authentication
    path('admin/', admin.site.urls),
    path('login/', auth_views.LoginView.as_view(template_name='scheduler/login.html'), name='login'),
    # Use next_page to redirect to the landing page after logout
    path('logout/', auth_views.LogoutView.as_view(next_page='landing_page'), name='logout'),

    # Public Portals
    # Name must be 'landing_page' to match your LOGOUT_REDIRECT_URL
    path('', views.landing_page, name='landing_page'),  
    path('student-portal/', views.student_portal, name='student_portal'),
    path('student-pdf/<str:group_name>/', views.export_student_pdf, name='export_student_pdf'), 

    # Staff Hub & Workspace
    path('dashboard/', views.dashboard, name='dashboard'),
    path('school/<str:school_name>/', views.school_detail, name='school_detail'),
    path('school/<str:school_name>/send/', views.school_bulk_send, name='school_bulk_send'),

    # Entry Management (CRUD)
    path('add-entry/', views.add_timetable_entry, name='add_entry'),
    path('edit-entry/<int:pk>/', views.edit_timetable_entry, name='edit_entry'),
    path('delete-entry/<int:pk>/', views.delete_timetable_entry, name='delete_entry'),

    # Export & System Automation
    path('export-pdf/', views.export_timetable_pdf, name='export_pdf'), 
    
    # ENSURE 'bulk_send_timetables' IS IN YOUR views.py OR REMOVE THIS LINE
    path('bulk-send/', views.bulk_send_timetables, name='bulk_send'),
    
    path('system-health/', views.system_health_check, name='system_health'),
]