from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from django.utils import timezone
from datetime import datetime, timedelta
from drf_spectacular.utils import extend_schema
from .models import Lesson, CalendarOverride
from .serializers import (
    LessonSerializer,
    LessonCreateUpdateSerializer,
    CalendarOverrideSerializer,
    CalendarOverrideCreateUpdateSerializer,
    WeeklyScheduleSerializer
)
from apps.core.permissions import IsAdminOrReadOnly, IsTeacherOfGroup
from apps.core.mixins import AuditableViewSetMixin
from apps.groups.models import Group
from django.contrib.auth import get_user_model

User = get_user_model()


class LessonListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all lessons or create a new lesson
    """
    queryset = Lesson.objects.all().select_related('group', 'room')
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['group', 'room', 'weekday', 'is_active']
    search_fields = ['group__name', 'room__name']
    ordering_fields = ['weekday', 'start_time', 'created_at']
    ordering = ['weekday', 'start_time']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return LessonCreateUpdateSerializer
        return LessonSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Teachers can only see lessons for their groups
        if self.request.user.role == User.TEACHER:
            queryset = queryset.filter(group__teacher=self.request.user)
        
        return queryset


class LessonDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a lesson
    """
    queryset = Lesson.objects.all().select_related('group', 'room')
    permission_classes = [IsTeacherOfGroup]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return LessonCreateUpdateSerializer
        return LessonSerializer


class CalendarOverrideListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all calendar overrides or create a new override
    """
    queryset = CalendarOverride.objects.all().select_related('group', 'room')
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['group', 'room', 'is_canceled', 'date']
    search_fields = ['group__name', 'room__name', 'note']
    ordering_fields = ['date', 'created_at']
    ordering = ['-date']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return CalendarOverrideCreateUpdateSerializer
        return CalendarOverrideSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Teachers can only see overrides for their groups
        if self.request.user.role == User.TEACHER:
            queryset = queryset.filter(group__teacher=self.request.user)
        
        return queryset


class CalendarOverrideDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a calendar override
    """
    queryset = CalendarOverride.objects.all().select_related('group', 'room')
    permission_classes = [IsTeacherOfGroup]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return CalendarOverrideCreateUpdateSerializer
        return CalendarOverrideSerializer


@extend_schema(
    responses={200: WeeklyScheduleSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def weekly_schedule(request):
    """
    Get weekly schedule for all groups or specific group
    """
    group_id = request.query_params.get('group_id')
    start_date = request.query_params.get('start_date')
    
    # Parse start date or use current week
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
    else:
        today = timezone.now().date()
        start_date = today - timedelta(days=today.weekday())  # Start of current week
    
    end_date = start_date + timedelta(days=6)  # End of week
    
    # Filter groups
    groups = Group.objects.filter(status='active')
    if group_id:
        groups = groups.filter(id=group_id)
    
    # Teachers can only see their groups
    if request.user.role == User.TEACHER:
        groups = groups.filter(teacher=request.user)
    
    schedule_data = []
    for group in groups:
        lessons = Lesson.objects.filter(group=group, is_active=True)
        overrides = CalendarOverride.objects.filter(
            group=group,
            date__range=[start_date, end_date]
        )
        
        schedule_data.append({
            'group_id': group.id,
            'group_name': group.name,
            'lessons': LessonSerializer(lessons, many=True).data,
            'overrides': CalendarOverrideSerializer(overrides, many=True).data
        })
    
    return Response(schedule_data)


@extend_schema(
    responses={200: LessonSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def daily_schedule(request):
    """
    Get daily schedule for a specific date
    """
    date_str = request.query_params.get('date')
    if not date_str:
        date_obj = timezone.now().date()
    else:
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            return Response(
                {'error': 'Invalid date format. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    weekday = date_obj.weekday()
    
    # Get regular lessons for this weekday
    lessons = Lesson.objects.filter(
        weekday=weekday,
        is_active=True,
        group__status='active'
    ).select_related('group', 'room')
    
    # Filter out lessons that have overrides for this date
    overrides = CalendarOverride.objects.filter(date=date_obj)
    override_group_ids = list(overrides.values_list('group_id', flat=True))
    lessons = lessons.exclude(group_id__in=override_group_ids)
    
    # Teachers can only see their lessons
    if request.user.role == User.TEACHER:
        lessons = lessons.filter(group__teacher=request.user)
    
    serializer = LessonSerializer(lessons, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'total_lessons': {'type': 'integer'},
        'active_lessons': {'type': 'integer'},
        'total_overrides': {'type': 'integer'},
        'canceled_lessons_this_week': {'type': 'integer'}
    }}}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def schedule_statistics(request):
    """
    Get schedule statistics
    """
    today = timezone.now().date()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    
    total_lessons = Lesson.objects.count()
    active_lessons = Lesson.objects.filter(is_active=True).count()
    total_overrides = CalendarOverride.objects.count()
    canceled_lessons_this_week = CalendarOverride.objects.filter(
        date__range=[week_start, week_end],
        is_canceled=True
    ).count()
    
    return Response({
        'total_lessons': total_lessons,
        'active_lessons': active_lessons,
        'total_overrides': total_overrides,
        'canceled_lessons_this_week': canceled_lessons_this_week
    })
