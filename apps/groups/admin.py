from django.contrib import admin
from django.utils.html import format_html
from .models import Group, GroupStudent


class GroupStudentInline(admin.TabularInline):
    model = GroupStudent
    extra = 0
    readonly_fields = ['joined_at', 'left_at']
    raw_id_fields = ['student']


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'course', 'teacher', 'room', 'status',
        'current_students_count', 'max_students', 'planned_start',
        'completion_percentage'
    ]
    list_filter = ['status', 'course', 'teacher', 'planned_start']
    search_fields = ['name', 'course__title', 'teacher__first_name', 'teacher__last_name']
    readonly_fields = [
        'current_students_count', 'available_spots', 'is_full',
        'completion_percentage', 'created_at', 'updated_at',
        'created_by', 'updated_by'
    ]
    raw_id_fields = ['course', 'teacher', 'room']
    inlines = [GroupStudentInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'course', 'teacher', 'room')
        }),
        ('Schedule', {
            'fields': ('planned_start', 'planned_end', 'actual_start', 'actual_end')
        }),
        ('Capacity & Status', {
            'fields': ('max_students', 'status')
        }),
        ('Statistics', {
            'fields': ('current_students_count', 'available_spots', 'is_full', 'completion_percentage'),
            'classes': ('collapse',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def current_students_count(self, obj):
        return obj.current_students_count
    current_students_count.short_description = 'Current Students'
    
    def completion_percentage(self, obj):
        percentage = obj.completion_percentage
        if percentage == 0:
            color = 'gray'
        elif percentage < 50:
            color = 'orange'
        elif percentage < 100:
            color = 'blue'
        else:
            color = 'green'
        
        return format_html(
            '<span style="color: {};">{:.1f}%</span>',
            color, percentage
        )
    completion_percentage.short_description = 'Completion'


@admin.register(GroupStudent)
class GroupStudentAdmin(admin.ModelAdmin):
    list_display = ['student', 'group', 'joined_at', 'is_active', 'left_at']
    list_filter = ['is_active', 'joined_at', 'group__status']
    search_fields = [
        'student__first_name', 'student__last_name',
        'group__name', 'group__course__title'
    ]
    readonly_fields = ['joined_at', 'left_at', 'created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['group', 'student']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('group', 'student', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('joined_at', 'left_at')
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
