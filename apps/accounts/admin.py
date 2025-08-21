from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.html import format_html
from .models import User, EmployeeProfile, StudentProfile


class EmployeeProfileInline(admin.StackedInline):
    model = EmployeeProfile
    can_delete = False
    verbose_name_plural = 'Employee Profile'
    fields = [
        'position', 'passport_series', 'passport_number',
        'passport_issued_by', 'passport_issued_date',
        'address', 'birth_date', 'hire_date', 'salary'
    ]


class StudentProfileInline(admin.StackedInline):
    model = StudentProfile
    can_delete = False
    verbose_name_plural = 'Student Profile'
    fields = [
        'parent_name', 'parent_phone', 'address', 'birth_date',
        'avatar', 'emergency_contact', 'emergency_phone', 'medical_info'
    ]


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = [
        'username', 'get_full_name', 'role', 'phone_masked',
        'email', 'is_active', 'date_joined'
    ]
    list_filter = ['role', 'is_active', 'date_joined']
    search_fields = ['username', 'first_name', 'last_name', 'email', 'phone']
    ordering = ['-date_joined']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'phone')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'phone', 'first_name', 'last_name', 'email')
        }),
    )
    
    def get_inline_instances(self, request, obj=None):
        if not obj:
            return []
        
        inlines = []
        if obj.is_student:
            inlines.append(StudentProfileInline(self.model, self.admin_site))
        else:
            inlines.append(EmployeeProfileInline(self.model, self.admin_site))
        
        return inlines
    
    def phone_masked(self, obj):
        from apps.core.utils import mask_phone_number
        return mask_phone_number(obj.phone)
    phone_masked.short_description = 'Phone'


@admin.register(EmployeeProfile)
class EmployeeProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'position', 'hire_date', 'salary']
    list_filter = ['position', 'hire_date']
    search_fields = ['user__first_name', 'user__last_name', 'position']
    raw_id_fields = ['user']


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'parent_name', 'parent_phone', 'birth_date']
    list_filter = ['birth_date']
    search_fields = [
        'user__first_name', 'user__last_name',
        'parent_name', 'parent_phone'
    ]
    raw_id_fields = ['user']
    
    def get_avatar_preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" width="50" height="50" style="border-radius: 50%;" />',
                obj.avatar.url
            )
        return "No avatar"
    get_avatar_preview.short_description = 'Avatar'
