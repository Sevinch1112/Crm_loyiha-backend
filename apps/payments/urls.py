from django.urls import path
from . import views

urlpatterns = [
    # Invoices
    path('invoices/', views.InvoiceListCreateView.as_view(), name='invoice_list_create'),
    path('invoices/<int:pk>/', views.InvoiceDetailView.as_view(), name='invoice_detail'),
    path('invoices/my/', views.my_invoices, name='my_invoices'),
    path('invoices/overdue/', views.overdue_invoices, name='overdue_invoices'),
    
    # Payments
    path('payments/', views.PaymentListCreateView.as_view(), name='payment_list_create'),
    path('payments/<int:pk>/', views.PaymentDetailView.as_view(), name='payment_detail'),
    path('payments/my/', views.my_payments, name='my_payments'),
    
    # Debt Management
    path('debt-snapshots/', views.DebtSnapshotListView.as_view(), name='debt_snapshot_list'),
    path('debt-snapshots/students-with-debt/', views.students_with_debt, name='students_with_debt_snapshots'),
    path('debt-snapshots/update-all/', views.update_all_debts, name='update_all_debts'),
    
    # Statistics
    path('payments/statistics/overview/', views.payment_statistics, name='payment_statistics'),
]
