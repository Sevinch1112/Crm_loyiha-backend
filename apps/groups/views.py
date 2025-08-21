from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from .models import Group, GroupStudent
from .serializers import (
    GroupSerializer,
    GroupCreateUpdateSerializer,
    GroupListSerializer,
    GroupStudentSerializer,
    GroupStudentCreateSerializer
)
from apps.core.permissions import IsAdminOrReadOnly, IsTeacherOfGroup
from apps.core.mixins import AuditableViewSetMixin
from django.contrib.auth import get_user_model

User = get_user_model()


class GroupListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all groups or create a new group
    """
    queryset = Group.objects.all().select_related('course', 'teacher', 'room')
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'course', 'teacher', 'room']
    search_fields = ['name', 'course__title', 'teacher__first_name', 'teacher__last_name']
    ordering_fields = ['name', 'planned_start', 'created_at']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return GroupCreateUpdateSerializer
        return GroupListSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Teachers can only see their own groups
        if self.request.user.role == User.TEACHER:
            queryset = queryset.filter(teacher=self.request.user)
        
        return queryset


class GroupDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a group
    """
    queryset = Group.objects.all().select_related('course', 'teacher', 'room').prefetch_related('students__student')
    permission_classes = [IsTeacherOfGroup]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return GroupCreateUpdateSerializer
        return GroupSerializer


class GroupStudentListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List group students or add student to group
    """
    serializer_class = GroupStudentSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['group', 'is_active']
    search_fields = ['student__first_name', 'student__last_name', 'group__name']
    
    def get_queryset(self):
        queryset = GroupStudent.objects.all().select_related('group', 'student')
        
        # Teachers can only see students from their groups
        if self.request.user.role == User.TEACHER:
            queryset = queryset.filter(group__teacher=self.request.user)
        
        return queryset
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return GroupStudentCreateSerializer
        return GroupStudentSerializer


class GroupStudentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a group student
    """
    queryset = GroupStudent.objects.all().select_related('group', 'student')
    serializer_class = GroupStudentSerializer
    permission_classes = [IsTeacherOfGroup]


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'message': {'type': 'string'}
    }}}
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def activate_group(request, pk):
    """
    Activate a group (change status from planning to active)
    """
    try:
        group = Group.objects.get(pk=pk)
    except Group.DoesNotExist:
        return Response({'error': 'Group not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permissions
    if request.user.role not in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
        if request.user.role != User.TEACHER or group.teacher != request.user:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    if group.status != 'planning':
        return Response(
            {'error': 'Only groups in planning status can be activated'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    group.activate()
    return Response({'message': 'Group activated successfully'})


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'message': {'type': 'string'}
    }}}
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def complete_group(request, pk):
    """
    Complete a group (change status from active to completed)
    """
    try:
        group = Group.objects.get(pk=pk)
    except Group.DoesNotExist:
        return Response({'error': 'Group not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permissions
    if request.user.role not in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
        if request.user.role != User.TEACHER or group.teacher != request.user:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    if group.status != 'active':
        return Response(
            {'error': 'Only active groups can be completed'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    group.complete()
    return Response({'message': 'Group completed successfully'})


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'message': {'type': 'string'}
    }}}
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def archive_group(request, pk):
    """
    Archive a group and deactivate all students
    """
    try:
        group = Group.objects.get(pk=pk)
    except Group.DoesNotExist:
        return Response({'error': 'Group not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permissions
    if request.user.role not in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
        return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    group.archive()
    return Response({'message': 'Group archived successfully'})


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'message': {'type': 'string'}
    }}}
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def remove_student_from_group(request, pk):
    """
    Remove student from group
    """
    try:
        group_student = GroupStudent.objects.get(pk=pk)
    except GroupStudent.DoesNotExist:
        return Response({'error': 'Group student not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Check permissions
    if request.user.role not in [User.SUPER_ADMIN, User.ADMINISTRATOR]:
        if request.user.role != User.TEACHER or group_student.group.teacher != request.user:
            return Response({'error': 'Permission denied'}, status=status.HTTP_403_FORBIDDEN)
    
    group_student.leave_group()
    return Response({'message': 'Student removed from group successfully'})


@extend_schema(
    responses={200: GroupListSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_groups(request):
    """
    Get groups for the current teacher
    """
    if request.user.role != User.TEACHER:
        return Response({'error': 'Only teachers can access this endpoint'}, status=status.HTTP_403_FORBIDDEN)
    
    groups = Group.objects.filter(teacher=request.user).select_related('course', 'room')
    serializer = GroupListSerializer(groups, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'total_groups': {'type': 'integer'},
        'active_groups': {'type': 'integer'},
        'planning_groups': {'type': 'integer'},
        'completed_groups': {'type': 'integer'},
        'total_students': {'type': 'integer'}
    }}}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def group_statistics(request):
    """
    Get group statistics
    """
    total_groups = Group.objects.count()
    active_groups = Group.objects.filter(status='active').count()
    planning_groups = Group.objects.filter(status='planning').count()
    completed_groups = Group.objects.filter(status='completed').count()
    total_students = GroupStudent.objects.filter(is_active=True).count()
    
    return Response({
        'total_groups': total_groups,
        'active_groups': active_groups,
        'planning_groups': planning_groups,
        'completed_groups': completed_groups,
        'total_students': total_students
    })
