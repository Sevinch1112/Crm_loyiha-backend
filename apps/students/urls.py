from django.urls import path
from . import views

urlpatterns = [
    # Students
    path('students/', views.StudentListCreateView.as_view(), name='student_list_create'),
    path('students/<int:pk>/', views.StudentDetailView.as_view(), name='student_detail'),
    path('students/with-debt/', views.students_with_debt, name='students_with_debt'),
    path('students/statistics/overview/', views.student_statistics, name='student_statistics'),
    path('students/my-profile/', views.my_profile, name='student_my_profile'),
    
    # Student Documents
    path('student-documents/', views.StudentDocumentListCreateView.as_view(), name='student_document_list_create'),
    path('student-documents/<int:pk>/', views.StudentDocumentDetailView.as_view(), name='student_document_detail'),
    
    # Student Notes
    path('student-notes/', views.StudentNoteListCreateView.as_view(), name='student_note_list_create'),
    path('student-notes/<int:pk>/', views.StudentNoteDetailView.as_view(), name='student_note_detail'),
    
    # Student Progress
    path('student-progress/', views.StudentProgressListCreateView.as_view(), name='student_progress_list_create'),
    path('student-progress/<int:pk>/', views.StudentProgressDetailView.as_view(), name='student_progress_detail'),
]
                