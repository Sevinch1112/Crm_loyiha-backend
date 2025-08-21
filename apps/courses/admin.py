from django.contrib import admin
from .models import Course


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'price_monthly', 'duration_months',
        'total_price', 'is_active', 'active_groups_count',
        'created_at'
    ]
    list_filter = ['is_active', 'duration_months', 'created_at']
    search_fields = ['title', 'description']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['slug', 'created_at', 'updated_at', 'created_by', 'updated_by']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'description')
        }),
        ('Pricing & Duration', {
            'fields': ('price_monthly', 'duration_months')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def total_price(self, obj):
        return f"{obj.total_price:,.0f} so'm"
    total_price.short_description = 'Total Price'
    
    def active_groups_count(self, obj):
        return obj.active_groups_count
    active_groups_count.short_description = 'Active Groups'
