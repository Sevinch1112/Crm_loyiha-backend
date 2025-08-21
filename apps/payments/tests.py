import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from datetime import date, timedelta
from decimal import Decimal
from .models import Invoice, Payment, DebtSnapshot

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def accountant_user():
    return User.objects.create_user(
        username='accountant',
        email='accountant@test.com',
        password='testpass123',
        role=User.ACCOUNTANT,
        phone='+998901234567'
    )


@pytest.fixture
def student_user():
    return User.objects.create_user(
        username='student',
        email='student@test.com',
        password='testpass123',
        role=User.STUDENT,
        phone='+998901234568'
    )


@pytest.fixture
def sample_invoice(student_user):
    tomorrow = date.today() + timedelta(days=1)
    return Invoice.objects.create(
        student=student_user,
        amount=Decimal('500000'),
        due_date=tomorrow,
        status='sent',
        description='Monthly fee'
    )


@pytest.mark.django_db
class TestInvoiceModel:
    def test_invoice_creation(self, student_user):
        tomorrow = date.today() + timedelta(days=1)
        invoice = Invoice.objects.create(
            student=student_user,
            amount=Decimal('500000'),
            due_date=tomorrow,
            description='Test invoice'
        )
        
        assert invoice.invoice_number is not None
        assert invoice.remaining_amount == Decimal('500000')
        assert not invoice.is_fully_paid
        assert not invoice.is_overdue

    def test_invoice_payment_tracking(self, sample_invoice):
        # Make partial payment
        Payment.objects.create(
            invoice=sample_invoice,
            paid_amount=Decimal('200000'),
            method='cash'
        )
        
        sample_invoice.refresh_from_db()
        assert sample_invoice.paid_amount == Decimal('200000')
        assert sample_invoice.remaining_amount == Decimal('300000')
        assert not sample_invoice.is_fully_paid

    def test_invoice_full_payment(self, sample_invoice):
        # Make full payment
        Payment.objects.create(
            invoice=sample_invoice,
            paid_amount=Decimal('500000'),
            method='cash'
        )
        
        sample_invoice.refresh_from_db()
        assert sample_invoice.is_fully_paid
        assert sample_invoice.status == 'paid'


@pytest.mark.django_db
class TestPaymentModel:
    def test_payment_creation(self, sample_invoice):
        payment = Payment.objects.create(
            invoice=sample_invoice,
            paid_amount=Decimal('100000'),
            method='card',
            note='Test payment'
        )
        
        assert payment.paid_amount == Decimal('100000')
        assert payment.method == 'card'

    def test_payment_validation(self, sample_invoice):
        # Try to pay more than remaining amount
        with pytest.raises(Exception):  # ValidationError
            payment = Payment(
                invoice=sample_invoice,
                paid_amount=Decimal('600000'),  # More than invoice amount
                method='cash'
            )
            payment.clean()


@pytest.mark.django_db
class TestDebtSnapshot:
    def test_debt_calculation(self, student_user):
        # Create unpaid invoice
        tomorrow = date.today() + timedelta(days=1)
        Invoice.objects.create(
            student=student_user,
            amount=Decimal('500000'),
            due_date=tomorrow,
            status='sent'
        )
        
        # Update debt snapshot
        snapshot = DebtSnapshot.update_student_debt(student_user)
        assert snapshot.total_debt == Decimal('500000')

    def test_overdue_debt_calculation(self, student_user):
        # Create overdue invoice
        yesterday = date.today() - timedelta(days=1)
        Invoice.objects.create(
            student=student_user,
            amount=Decimal('300000'),
            due_date=yesterday,
            status='overdue'
        )
        
        # Update debt snapshot
        snapshot = DebtSnapshot.update_student_debt(student_user)
        assert snapshot.overdue_debt == Decimal('300000')


@pytest.mark.django_db
class TestPaymentViews:
    def test_invoice_list(self, api_client, accountant_user, sample_invoice):
        api_client.force_authenticate(user=accountant_user)
        url = reverse('invoice_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_create_invoice(self, api_client, accountant_user, student_user):
        api_client.force_authenticate(user=accountant_user)
        url = reverse('invoice_list_create')
        tomorrow = date.today() + timedelta(days=1)
        
        data = {
            'student': student_user.id,
            'amount': '600000',
            'due_date': tomorrow.strftime('%Y-%m-%d'),
            'status': 'sent',
            'description': 'New invoice'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Invoice.objects.filter(description='New invoice').exists()

    def test_create_payment(self, api_client, accountant_user, sample_invoice):
        api_client.force_authenticate(user=accountant_user)
        url = reverse('payment_list_create')
        data = {
            'invoice': sample_invoice.id,
            'paid_amount': '200000',
            'method': 'cash',
            'note': 'Test payment'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Payment.objects.filter(note='Test payment').exists()

    def test_my_invoices_endpoint(self, api_client, student_user, sample_invoice):
        api_client.force_authenticate(user=student_user)
        url = reverse('my_invoices')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1

    def test_payment_statistics(self, api_client, accountant_user, sample_invoice):
        # Make a payment
        Payment.objects.create(
            invoice=sample_invoice,
            paid_amount=Decimal('100000'),
            method='cash'
        )
        
        api_client.force_authenticate(user=accountant_user)
        url = reverse('payment_statistics')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert 'total_invoices' in response.data
        assert 'total_revenue' in response.data

    def test_overdue_invoices_endpoint(self, api_client, accountant_user, student_user):
        # Create overdue invoice
        yesterday = date.today() - timedelta(days=1)
        Invoice.objects.create(
            student=student_user,
            amount=Decimal('300000'),
            due_date=yesterday,
            status='sent'
        )
        
        api_client.force_authenticate(user=accountant_user)
        url = reverse('overdue_invoices')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
