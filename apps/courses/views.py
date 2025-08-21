from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from drf_spectacular.utils import extend_schema
from .models import Course
from .serializers import (
    CourseSerializer,
    CourseCreateUpdateSerializer,
    CourseListSerializer
)
from apps.core.permissions import IsAdminOrReadOnly
from apps.core.mixins import AuditableViewSetMixin


class CourseListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all courses or create a new course
    """
    queryset = Course.objects.all()
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active', 'duration_months']
    search_fields = ['title', 'description']
    ordering_fields = ['title', 'price_monthly', 'duration_months', 'created_at']
    ordering = ['title']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CourseCreateUpdateSerializer
        return CourseListSerializer


class CourseDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a course
    """
    queryset = Course.objects.all()
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return CourseCreateUpdateSerializer
        return CourseSerializer


@extend_schema(
    responses={200: CourseListSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def active_courses(request):
    """
    Get list of active courses
    """
    courses = Course.objects.filter(is_active=True)
    serializer = CourseListSerializer(courses, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'total_courses': {'type': 'integer'},
        'active_courses': {'type': 'integer'},
        'total_revenue_potential': {'type': 'number'}
    }}}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def course_statistics(request):
    """
    Get course statistics
    """
    total_courses = Course.objects.count()
    active_courses = Course.objects.filter(is_active=True).count()
    
    # Calculate total revenue potential
    total_revenue = sum(
        course.total_price * course.total_students_count
        for course in Course.objects.filter(is_active=True)
    )
    
    return Response({
        'total_courses': total_courses,
        'active_courses': active_courses,
        'total_revenue_potential': total_revenue
    })
