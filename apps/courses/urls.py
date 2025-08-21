from django.urls import path
from . import views

urlpatterns = [
    path('courses/', views.CourseListCreateView.as_view(), name='course_list_create'),
    path('courses/<slug:slug>/', views.CourseDetailView.as_view(), name='course_detail'),
    path('courses/active/list/', views.active_courses, name='active_courses'),
    path('courses/statistics/overview/', views.course_statistics, name='course_statistics'),
]
