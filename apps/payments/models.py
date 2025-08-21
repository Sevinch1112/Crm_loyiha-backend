from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from decimal import Decimal
from apps.core.models import AuditableModel
from apps.core.utils import generate_invoice_number
from django.contrib.auth import get_user_model

User = get_user_model()


class Invoice(AuditableModel):
    """
    Invoice model for billing students
    """
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('sent', 'Sent'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
        ('cancelled', 'Cancelled'),
    ]
    
    invoice_number = models.CharField(max_length=50, unique=True, blank=True)
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='invoices',
        limit_choices_to={'role': User.STUDENT}
    )
    group = models.ForeignKey(
        'groups.Group',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='invoices'
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    issued_at = models.DateTimeField(auto_now_add=True)
    description = models.TextField(blank=True)
    
    class Meta:
        db_table = 'payments_invoice'
        verbose_name = 'Invoice'
        verbose_name_plural = 'Invoices'
        ordering = ['-issued_at']
    
    def __str__(self):
        return f"{self.invoice_number} - {self.student.get_full_name()}"
    
    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = generate_invoice_number()
        super().save(*args, **kwargs)
    
    def clean(self):
        """
        Validate invoice constraints
        """
        if self.amount <= 0:
            raise ValidationError("Invoice amount must be greater than 0")
        
        if self.due_date < timezone.now().date():
            raise ValidationError("Due date cannot be in the past")
    
    @property
    def paid_amount(self):
        """Calculate total paid amount for this invoice"""
        return self.payments.aggregate(
            total=models.Sum('paid_amount')
        )['total'] or Decimal('0.00')
    
    @property
    def remaining_amount(self):
        """Calculate remaining amount to be paid"""
        return self.amount - self.paid_amount
    
    @property
    def is_fully_paid(self):
        """Check if invoice is fully paid"""
        return self.remaining_amount <= 0
    
    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        return (
            self.status not in ['paid', 'cancelled'] and
            self.due_date < timezone.now().date()
        )
    
    def mark_as_paid(self):
        """Mark invoice as paid"""
        if self.is_fully_paid:
            self.status = 'paid'
            self.save()


class Payment(AuditableModel):
    """
    Payment model for recording payments
    """
    PAYMENT_METHODS = [
        ('cash', 'Cash'),
        ('card', 'Card'),
        ('bank_transfer', 'Bank Transfer'),
        ('online', 'Online Payment'),
        ('other', 'Other'),
    ]
    
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='payments'
    )
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_at = models.DateTimeField(default=timezone.now)
    method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='cash')
    note = models.TextField(blank=True)
    receipt_number = models.CharField(max_length=100, blank=True)
    
    class Meta:
        db_table = 'payments_payment'
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
        ordering = ['-paid_at']
    
    def __str__(self):
        return f"Payment {self.paid_amount} for {self.invoice.invoice_number}"
    
    def clean(self):
        """
        Validate payment constraints
        """
        if self.paid_amount <= 0:
            raise ValidationError("Payment amount must be greater than 0")
        
        if self.paid_amount > self.invoice.remaining_amount:
            raise ValidationError("Payment amount cannot exceed remaining invoice amount")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
        
        # Update invoice status if fully paid
        self.invoice.mark_as_paid()


class DebtSnapshot(AuditableModel):
    """
    Snapshot of student debt at specific dates
    """
    snapshot_date = models.DateField(default=timezone.now)
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='debt_snapshots',
        limit_choices_to={'role': User.STUDENT}
    )
    total_debt = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    overdue_debt = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    class Meta:
        db_table = 'payments_debt_snapshot'
        verbose_name = 'Debt Snapshot'
        verbose_name_plural = 'Debt Snapshots'
        unique_together = ['snapshot_date', 'student']
        ordering = ['-snapshot_date']
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.snapshot_date} (Debt: {self.total_debt})"
    
    @classmethod
    def update_student_debt(cls, student):
        """
        Update debt snapshot for a specific student
        """
        today = timezone.now().date()
        
        # Calculate total debt
        unpaid_invoices = Invoice.objects.filter(
            student=student,
            status__in=['sent', 'overdue']
        )
        
        total_debt = sum(invoice.remaining_amount for invoice in unpaid_invoices)
        overdue_debt = sum(
            invoice.remaining_amount for invoice in unpaid_invoices
            if invoice.is_overdue
        )
        
        # Update or create snapshot
        snapshot, created = cls.objects.update_or_create(
            snapshot_date=today,
            student=student,
            defaults={
                'total_debt': total_debt,
                'overdue_debt': overdue_debt
            }
        )
        
        return snapshot
    
    @classmethod
    def update_all_debts(cls):
        """
        Update debt snapshots for all students
        """
        students = User.objects.filter(role=User.STUDENT, is_active=True)
        for student in students:
            cls.update_student_debt(student)
