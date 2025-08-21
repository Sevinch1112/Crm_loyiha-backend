from django.contrib import admin
from django.utils.html import format_html
from .models import Lesson, CalendarOverride


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = [
        'group', 'room', 'weekday_display', 'start_time',
        'end_time', 'duration_hours', 'is_active'
    ]
    list_filter = ['weekday', 'is_active', 'room', 'created_at']
    search_fields = ['group__name', 'room__name']
    readonly_fields = ['duration_hours', 'created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['group', 'room']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('group', 'room', 'weekday')
        }),
        ('Time', {
            'fields': ('start_time', 'end_time', 'duration_hours')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def weekday_display(self, obj):
        return obj.get_weekday_display()
    weekday_display.short_description = 'Weekday'
    
    def duration_hours(self, obj):
        return f"{obj.duration_hours:.1f} hours"
    duration_hours.short_description = 'Duration'


@admin.register(CalendarOverride)
class CalendarOverrideAdmin(admin.ModelAdmin):
    list_display = [
        'group', 'date', 'status_display', 'room',
        'start_time', 'end_time', 'duration_hours'
    ]
    list_filter = ['is_canceled', 'date', 'room', 'created_at']
    search_fields = ['group__name', 'room__name', 'note']
    readonly_fields = ['duration_hours', 'created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['group', 'room']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('date', 'group', 'is_canceled')
        }),
        ('Rescheduled Details', {
            'fields': ('room', 'start_time', 'end_time', 'duration_hours'),
            'description': 'Only required if not canceled'
        }),
        ('Notes', {
            'fields': ('note',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def status_display(self, obj):
        if obj.is_canceled:
            return format_html('<span style="color: red;">Canceled</span>')
        else:
            return format_html('<span style="color: blue;">Rescheduled</span>')
    status_display.short_description = 'Status'
    
    def duration_hours(self, obj):
        if obj.duration_hours > 0:
            return f"{obj.duration_hours:.1f} hours"
        return "N/A"
    duration_hours.short_description = 'Duration'
