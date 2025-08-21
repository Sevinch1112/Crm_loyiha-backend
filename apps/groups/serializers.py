from rest_framework import serializers
from django.utils import timezone
from .models import Group, GroupStudent
from apps.accounts.serializers import UserSerializer
from apps.courses.serializers import CourseListSerializer
from apps.rooms.serializers import RoomSerializer


class GroupStudentSerializer(serializers.ModelSerializer):
    """
    Serializer for GroupStudent model
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_phone = serializers.CharField(source='student.phone', read_only=True)
    student_details = UserSerializer(source='student', read_only=True)
    
    class Meta:
        model = GroupStudent
        fields = [
            'id', 'student', 'student_name', 'student_phone',
            'student_details', 'joined_at', 'left_at', 'is_active'
        ]
        read_only_fields = ['joined_at', 'left_at']


class GroupSerializer(serializers.ModelSerializer):
    """
    Serializer for Group model
    """
    course_details = CourseListSerializer(source='course', read_only=True)
    teacher_name = serializers.CharField(source='teacher.get_full_name', read_only=True)
    teacher_details = UserSerializer(source='teacher', read_only=True)
    room_details = RoomSerializer(source='room', read_only=True)
    students = GroupStudentSerializer(many=True, read_only=True)
    current_students_count = serializers.ReadOnlyField()
    available_spots = serializers.ReadOnlyField()
    is_full = serializers.ReadOnlyField()
    completion_percentage = serializers.ReadOnlyField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Group
        fields = [
            'id', 'name', 'course', 'course_details', 'teacher',
            'teacher_name', 'teacher_details', 'room', 'room_details',
            'status', 'planned_start', 'planned_end', 'actual_start',
            'actual_end', 'max_students', 'current_students_count',
            'available_spots', 'is_full', 'completion_percentage',
            'students', 'created_at', 'created_by_name'
        ]
        read_only_fields = ['actual_start', 'actual_end', 'created_at']


class GroupCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating groups
    """
    class Meta:
        model = Group
        fields = [
            'name', 'course', 'teacher', 'room', 'planned_start',
            'planned_end', 'max_students'
        ]
    
    def validate(self, attrs):
        """
        Validate group data
        """
        if attrs['planned_start'] >= attrs['planned_end']:
            raise serializers.ValidationError("Planned start date must be before planned end date")
        
        if attrs['planned_start'] < timezone.now().date():
            raise serializers.ValidationError("Planned start date cannot be in the past")
        
        teacher = attrs.get('teacher')
        if teacher and teacher.role != teacher.TEACHER:
            raise serializers.ValidationError("Only teachers can be assigned to groups")
        
        room = attrs.get('room')
        max_students = attrs.get('max_students', 15)
        if room and max_students > room.capacity:
            raise serializers.ValidationError(
                f"Max students ({max_students}) cannot exceed room capacity ({room.capacity})"
            )
        
        return attrs


class GroupStudentCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for adding students to groups
    """
    class Meta:
        model = GroupStudent
        fields = ['group', 'student']
    
    def validate(self, attrs):
        """
        Validate group student data
        """
        group = attrs['group']
        student = attrs['student']
        
        if student.role != student.STUDENT:
            raise serializers.ValidationError("Only students can be added to groups")
        
        # Check if student is already in the group
        if GroupStudent.objects.filter(group=group, student=student, is_active=True).exists():
            raise serializers.ValidationError("Student is already in this group")
        
        if group.is_full:
            raise serializers.ValidationError("Group is at maximum capacity")
        
        return attrs


class GroupListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for group lists
    """
    course_title = serializers.CharField(source='course.title', read_only=True)
    teacher_name = serializers.CharField(source='teacher.get_full_name', read_only=True)
    room_name = serializers.CharField(source='room.name', read_only=True)
    current_students_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Group
        fields = [
            'id', 'name', 'course_title', 'teacher_name', 'room_name',
            'status', 'planned_start', 'planned_end', 'max_students',
            'current_students_count'
        ]
