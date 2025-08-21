from django.contrib import admin
from django.utils.html import format_html
from .models import Room, RoomBooking


@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'capacity', 'location', 'is_active',
        'current_bookings_count', 'created_at'
    ]
    list_filter = ['is_active', 'capacity', 'created_at']
    search_fields = ['name', 'location']
    readonly_fields = ['created_at', 'updated_at', 'created_by', 'updated_by']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'capacity', 'location')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def current_bookings_count(self, obj):
        return obj.current_bookings_count
    current_bookings_count.short_description = 'Today\'s Bookings'


@admin.register(RoomBooking)
class RoomBookingAdmin(admin.ModelAdmin):
    list_display = [
        'room', 'date', 'start_time', 'end_time',
        'group', 'status', 'duration_hours', 'is_past'
    ]
    list_filter = ['status', 'date', 'room', 'created_at']
    search_fields = ['room__name', 'group__name', 'note']
    readonly_fields = ['duration_hours', 'is_past', 'created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['room', 'group']
    
    fieldsets = (
        ('Booking Information', {
            'fields': ('room', 'group', 'date', 'start_time', 'end_time')
        }),
        ('Status & Notes', {
            'fields': ('status', 'note')
        }),
        ('Calculated Fields', {
            'fields': ('duration_hours', 'is_past'),
            'classes': ('collapse',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def duration_hours(self, obj):
        return f"{obj.duration_hours:.1f} hours"
    duration_hours.short_description = 'Duration'
    
    def is_past(self, obj):
        if obj.is_past:
            return format_html('<span style="color: red;">Past</span>')
        return format_html('<span style="color: green;">Future</span>')
    is_past.short_description = 'Status'
