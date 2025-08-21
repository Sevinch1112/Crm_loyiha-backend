from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Payment, Invoice, DebtSnapshot


@receiver(post_save, sender=Payment)
def update_debt_on_payment(sender, instance, created, **kwargs):
    """
    Update debt snapshot when payment is made
    """
    if created:
        DebtSnapshot.update_student_debt(instance.invoice.student)


@receiver(post_save, sender=Invoice)
def update_debt_on_invoice_change(sender, instance, **kwargs):
    """
    Update debt snapshot when invoice is created or updated
    """
    DebtSnapshot.update_student_debt(instance.student)


@receiver(post_delete, sender=Invoice)
def update_debt_on_invoice_delete(sender, instance, **kwargs):
    """
    Update debt snapshot when invoice is deleted
    """
    DebtSnapshot.update_student_debt(instance.student)
