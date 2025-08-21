from django.urls import path
from . import views

urlpatterns = [
    # Groups
    path('groups/', views.GroupListCreateView.as_view(), name='group_list_create'),
    path('groups/<int:pk>/', views.GroupDetailView.as_view(), name='group_detail'),
    path('groups/<int:pk>/activate/', views.activate_group, name='activate_group'),
    path('groups/<int:pk>/complete/', views.complete_group, name='complete_group'),
    path('groups/<int:pk>/archive/', views.archive_group, name='archive_group'),
    path('groups/my/', views.my_groups, name='my_groups'),
    path('groups/statistics/overview/', views.group_statistics, name='group_statistics'),
    
    # Group Students
    path('group-students/', views.GroupStudentListCreateView.as_view(), name='group_student_list_create'),
    path('group-students/<int:pk>/', views.GroupStudentDetailView.as_view(), name='group_student_detail'),
    path('group-students/<int:pk>/remove/', views.remove_student_from_group, name='remove_student_from_group'),
]
