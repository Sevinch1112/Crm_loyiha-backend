from django.contrib import admin
from django.utils.html import format_html
from .models import StudentDocument, StudentNote, StudentProgress


@admin.register(StudentDocument)
class StudentDocumentAdmin(admin.ModelAdmin):
    list_display = ['student', 'document_type', 'title', 'file_size', 'created_at']
    list_filter = ['document_type', 'created_at']
    search_fields = ['student__first_name', 'student__last_name', 'title']
    readonly_fields = ['file_size', 'created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['student']
    
    def file_size(self, obj):
        if obj.file:
            size = obj.file.size
            if size < 1024:
                return f"{size} bytes"
            elif size < 1024 * 1024:
                return f"{size / 1024:.1f} KB"
            else:
                return f"{size / (1024 * 1024):.1f} MB"
        return "No file"
    file_size.short_description = 'File Size'


@admin.register(StudentNote)
class StudentNoteAdmin(admin.ModelAdmin):
    list_display = ['student', 'note_type', 'title', 'is_important', 'created_at', 'created_by']
    list_filter = ['note_type', 'is_important', 'created_at']
    search_fields = ['student__first_name', 'student__last_name', 'title', 'content']
    readonly_fields = ['created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['student']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('student', 'created_by')


@admin.register(StudentProgress)
class StudentProgressAdmin(admin.ModelAdmin):
    list_display = [
        'student', 'group', 'month', 'attendance_percentage',
        'average_score', 'created_at'
    ]
    list_filter = ['month', 'group', 'created_at']
    search_fields = [
        'student__first_name', 'student__last_name',
        'group__name'
    ]
    readonly_fields = ['created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['student', 'group']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('student', 'group')
    