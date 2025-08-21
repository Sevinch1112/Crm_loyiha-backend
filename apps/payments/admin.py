from django.contrib import admin
from django.utils.html import format_html
from .models import Invoice, Payment, DebtSnapshot


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = [
        'invoice_number', 'student', 'amount', 'paid_amount',
        'remaining_amount', 'due_date', 'status', 'is_overdue'
    ]
    list_filter = ['status', 'due_date', 'issued_at']
    search_fields = ['invoice_number', 'student__first_name', 'student__last_name']
    readonly_fields = [
        'invoice_number', 'paid_amount', 'remaining_amount',
        'is_fully_paid', 'is_overdue', 'issued_at',
        'created_at', 'updated_at', 'created_by', 'updated_by'
    ]
    raw_id_fields = ['student', 'group']
    
    fieldsets = (
        ('Invoice Information', {
            'fields': ('invoice_number', 'student', 'group', 'amount', 'due_date')
        }),
        ('Status & Description', {
            'fields': ('status', 'description')
        }),
        ('Payment Information', {
            'fields': ('paid_amount', 'remaining_amount', 'is_fully_paid'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('issued_at', 'is_overdue'),
            'classes': ('collapse',)
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def paid_amount(self, obj):
        return f"{obj.paid_amount:,.0f} so'm"
    paid_amount.short_description = 'Paid Amount'
    
    def remaining_amount(self, obj):
        amount = obj.remaining_amount
        if amount > 0:
            return format_html('<span style="color: red;">{:,.0f} so\'m</span>', amount)
        return format_html('<span style="color: green;">Fully Paid</span>')
    remaining_amount.short_description = 'Remaining'
    
    def is_overdue(self, obj):
        if obj.is_overdue:
            return format_html('<span style="color: red;">Overdue</span>')
        return format_html('<span style="color: green;">On Time</span>')
    is_overdue.short_description = 'Status'


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = [
        'invoice', 'paid_amount', 'method', 'paid_at',
        'receipt_number', 'created_by'
    ]
    list_filter = ['method', 'paid_at', 'created_at']
    search_fields = ['invoice__invoice_number', 'receipt_number', 'note']
    readonly_fields = ['created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['invoice']
    
    fieldsets = (
        ('Payment Information', {
            'fields': ('invoice', 'paid_amount', 'paid_at', 'method')
        }),
        ('Details', {
            'fields': ('receipt_number', 'note')
        }),
        ('Audit Information', {
            'fields': ('created_at', 'updated_at', 'created_by', 'updated_by'),
            'classes': ('collapse',)
        }),
    )
    
    def paid_amount(self, obj):
        return f"{obj.paid_amount:,.0f} so'm"
    paid_amount.short_description = 'Amount'


@admin.register(DebtSnapshot)
class DebtSnapshotAdmin(admin.ModelAdmin):
    list_display = [
        'student', 'snapshot_date', 'total_debt',
        'overdue_debt', 'created_at'
    ]
    list_filter = ['snapshot_date', 'created_at']
    search_fields = ['student__first_name', 'student__last_name']
    readonly_fields = ['created_at', 'updated_at', 'created_by', 'updated_by']
    raw_id_fields = ['student']
    
    def total_debt(self, obj):
        if obj.total_debt > 0:
            return format_html('<span style="color: red;">{:,.0f} so\'m</span>', obj.total_debt)
        return format_html('<span style="color: green;">No Debt</span>')
    total_debt.short_description = 'Total Debt'
    
    def overdue_debt(self, obj):
        if obj.overdue_debt > 0:
            return format_html('<span style="color: red;">{:,.0f} so\'m</span>', obj.overdue_debt)
        return format_html('<span style="color: green;">No Overdue</span>')
    overdue_debt.short_description = 'Overdue Debt'
    