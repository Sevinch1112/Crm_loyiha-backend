from django.urls import path
from . import views

urlpatterns = [
    # Lessons
    path('lessons/', views.LessonListCreateView.as_view(), name='lesson_list_create'),
    path('lessons/<int:pk>/', views.LessonDetailView.as_view(), name='lesson_detail'),
    
    # Calendar Overrides
    path('calendar-overrides/', views.CalendarOverrideListCreateView.as_view(), name='calendar_override_list_create'),
    path('calendar-overrides/<int:pk>/', views.CalendarOverrideDetailView.as_view(), name='calendar_override_detail'),
    
    # Schedule Views
    path('schedules/weekly/', views.weekly_schedule, name='weekly_schedule'),
    path('schedules/daily/', views.daily_schedule, name='daily_schedule'),
    path('schedules/statistics/overview/', views.schedule_statistics, name='schedule_statistics'),
]
