from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from drf_spectacular.utils import extend_schema
from django.contrib.auth import get_user_model
from .models import StudentDocument, StudentNote, StudentProgress
from .serializers import (
    StudentDetailSerializer,
    StudentListSerializer,
    StudentCreateUpdateSerializer,
    StudentDocumentSerializer,
    StudentNoteSerializer,
    StudentProgressSerializer
)
from apps.core.permissions import IsAdminOrReadOnly, IsSelfOrAdmin, IsAccountant
from apps.core.mixins import AuditableViewSetMixin

User = get_user_model()


class StudentListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all students or create a new student
    """
    queryset = User.objects.filter(role=User.STUDENT).select_related('student_profile')
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active']
    search_fields = [
        'username', 'first_name', 'last_name', 'email', 'phone',
        'student_profile__parent_name', 'student_profile__parent_phone'
    ]
    ordering_fields = ['date_joined', 'first_name', 'last_name']
    ordering = ['-date_joined']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return StudentCreateUpdateSerializer
        return StudentListSerializer


class StudentDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a student
    """
    queryset = User.objects.filter(role=User.STUDENT).select_related('student_profile').prefetch_related(
        'documents', 'notes', 'progress_records'
    )
    permission_classes = [IsSelfOrAdmin]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return StudentCreateUpdateSerializer
        return StudentDetailSerializer


class StudentDocumentListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List student documents or upload a new document
    """
    serializer_class = StudentDocumentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['student', 'document_type']
    search_fields = ['title', 'description']
    
    def get_queryset(self):
        queryset = StudentDocument.objects.all()
        
        # Students can only see their own documents
        if self.request.user.role == User.STUDENT:
            queryset = queryset.filter(student=self.request.user)
        
        return queryset


class StudentDocumentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a student document
    """
    serializer_class = StudentDocumentSerializer
    permission_classes = [IsSelfOrAdmin]
    
    def get_queryset(self):
        queryset = StudentDocument.objects.all()
        
        # Students can only access their own documents
        if self.request.user.role == User.STUDENT:
            queryset = queryset.filter(student=self.request.user)
        
        return queryset


class StudentNoteListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List student notes or create a new note
    """
    serializer_class = StudentNoteSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['student', 'note_type', 'is_important']
    search_fields = ['title', 'content']
    ordering = ['-created_at']
    
    def get_queryset(self):
        queryset = StudentNote.objects.all()
        
        # Students can see their own notes (read-only)
        if self.request.user.role == User.STUDENT:
            queryset = queryset.filter(student=self.request.user)
        
        return queryset


class StudentNoteDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a student note
    """
    serializer_class = StudentNoteSerializer
    permission_classes = [IsAdminOrReadOnly]
    
    def get_queryset(self):
        queryset = StudentNote.objects.all()
        
        # Students can see their own notes (read-only)
        if self.request.user.role == User.STUDENT:
            queryset = queryset.filter(student=self.request.user)
        
        return queryset


class StudentProgressListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List student progress records or create a new record
    """
    serializer_class = StudentProgressSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'group', 'month']
    ordering = ['-month']
    
    def get_queryset(self):
        queryset = StudentProgress.objects.all().select_related('student', 'group')
        
        # Students can see their own progress
        if self.request.user.role == User.STUDENT:
            queryset = queryset.filter(student=self.request.user)
        # Teachers can see progress for their groups
        elif self.request.user.role == User.TEACHER:
            queryset = queryset.filter(group__teacher=self.request.user)
        
        return queryset


class StudentProgressDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a student progress record
    """
    serializer_class = StudentProgressSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        queryset = StudentProgress.objects.all().select_related('student', 'group')
        
        # Students can see their own progress
        if self.request.user.role == User.STUDENT:
            queryset = queryset.filter(student=self.request.user)
        # Teachers can see progress for their groups
        elif self.request.user.role == User.TEACHER:
            queryset = queryset.filter(group__teacher=self.request.user)
        
        return queryset


@extend_schema(
    responses={200: StudentListSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def students_with_debt(request):
    """
    Get list of students with outstanding debt
    """
    from apps.payments.models import DebtSnapshot
    
    # Get students with debt > 0
    debt_snapshots = DebtSnapshot.objects.filter(
        total_debt__gt=0
    ).select_related('student').order_by('-total_debt')
    
    students = [snapshot.student for snapshot in debt_snapshots]
    serializer = StudentListSerializer(students, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'total_students': {'type': 'integer'},
        'active_students': {'type': 'integer'},
        'students_with_debt': {'type': 'integer'},
        'total_debt_amount': {'type': 'number'}
    }}}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def student_statistics(request):
    """
    Get student statistics
    """
    from apps.payments.models import DebtSnapshot
    
    total_students = User.objects.filter(role=User.STUDENT).count()
    active_students = User.objects.filter(role=User.STUDENT, is_active=True).count()
    
    # Debt statistics
    debt_snapshots = DebtSnapshot.objects.filter(total_debt__gt=0)
    students_with_debt = debt_snapshots.count()
    total_debt_amount = sum(snapshot.total_debt for snapshot in debt_snapshots)
    
    return Response({
        'total_students': total_students,
        'active_students': active_students,
        'students_with_debt': students_with_debt,
        'total_debt_amount': float(total_debt_amount)
    })


@extend_schema(
    responses={200: StudentDetailSerializer}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_profile(request):
    """
    Get current student's profile (for student users)
    """
    if request.user.role != User.STUDENT:
        return Response(
            {'error': 'Only students can access this endpoint'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    serializer = StudentDetailSerializer(request.user, context={'request': request})
    return Response(serializer.data)
