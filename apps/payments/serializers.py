from rest_framework import serializers
from django.utils import timezone
from .models import Invoice, Payment, DebtSnapshot
from apps.core.utils import format_currency


class PaymentSerializer(serializers.ModelSerializer):
    """
    Serializer for Payment model
    """
    paid_amount_formatted = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Payment
        fields = [
            'id', 'invoice', 'paid_amount', 'paid_amount_formatted',
            'paid_at', 'method', 'note', 'receipt_number',
            'created_at', 'created_by_name'
        ]
        read_only_fields = ['created_at']
    
    def get_paid_amount_formatted(self, obj):
        return format_currency(obj.paid_amount)


class InvoiceSerializer(serializers.ModelSerializer):
    """
    Serializer for Invoice model
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    amount_formatted = serializers.SerializerMethodField()
    paid_amount = serializers.ReadOnlyField()
    paid_amount_formatted = serializers.SerializerMethodField()
    remaining_amount = serializers.ReadOnlyField()
    remaining_amount_formatted = serializers.SerializerMethodField()
    is_fully_paid = serializers.ReadOnlyField()
    is_overdue = serializers.ReadOnlyField()
    payments = PaymentSerializer(many=True, read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'student', 'student_name',
            'group', 'group_name', 'amount', 'amount_formatted',
            'paid_amount', 'paid_amount_formatted', 'remaining_amount',
            'remaining_amount_formatted', 'due_date', 'status',
            'is_fully_paid', 'is_overdue', 'issued_at', 'description',
            'payments', 'created_at', 'created_by_name'
        ]
        read_only_fields = ['invoice_number', 'issued_at', 'created_at']
    
    def get_amount_formatted(self, obj):
        return format_currency(obj.amount)
    
    def get_paid_amount_formatted(self, obj):
        return format_currency(obj.paid_amount)
    
    def get_remaining_amount_formatted(self, obj):
        return format_currency(obj.remaining_amount)


class InvoiceCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating invoices
    """
    class Meta:
        model = Invoice
        fields = [
            'student', 'group', 'amount', 'due_date',
            'status', 'description'
        ]
    
    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than 0")
        return value
    
    def validate_due_date(self, value):
        if value < timezone.now().date():
            raise serializers.ValidationError("Due date cannot be in the past")
        return value


class PaymentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating payments
    """
    class Meta:
        model = Payment
        fields = [
            'invoice', 'paid_amount', 'paid_at', 'method',
            'note', 'receipt_number'
        ]
    
    def validate_paid_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Payment amount must be greater than 0")
        return value
    
    def validate(self, attrs):
        """
        Validate payment against invoice
        """
        invoice = attrs['invoice']
        paid_amount = attrs['paid_amount']
        
        if paid_amount > invoice.remaining_amount:
            raise serializers.ValidationError(
                f"Payment amount ({paid_amount}) cannot exceed remaining amount ({invoice.remaining_amount})"
            )
        
        return attrs


class DebtSnapshotSerializer(serializers.ModelSerializer):
    """
    Serializer for DebtSnapshot model
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    total_debt_formatted = serializers.SerializerMethodField()
    overdue_debt_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = DebtSnapshot
        fields = [
            'id', 'snapshot_date', 'student', 'student_name',
            'total_debt', 'total_debt_formatted', 'overdue_debt',
            'overdue_debt_formatted', 'created_at'
        ]
        read_only_fields = ['created_at']
    
    def get_total_debt_formatted(self, obj):
        return format_currency(obj.total_debt)
    
    def get_overdue_debt_formatted(self, obj):
        return format_currency(obj.overdue_debt)


class InvoiceListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for invoice lists
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    amount_formatted = serializers.SerializerMethodField()
    remaining_amount = serializers.ReadOnlyField()
    remaining_amount_formatted = serializers.SerializerMethodField()
    is_overdue = serializers.ReadOnlyField()
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'invoice_number', 'student_name', 'amount',
            'amount_formatted', 'remaining_amount', 'remaining_amount_formatted',
            'due_date', 'status', 'is_overdue', 'issued_at'
        ]
    
    def get_amount_formatted(self, obj):
        return format_currency(obj.amount)
    
    def get_remaining_amount_formatted(self, obj):
        return format_currency(obj.remaining_amount)
