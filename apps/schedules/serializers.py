from rest_framework import serializers
from django.utils import timezone
from .models import Lesson, CalendarOverride
from apps.groups.serializers import GroupListSerializer
from apps.rooms.serializers import RoomSerializer


class LessonSerializer(serializers.ModelSerializer):
    """
    Serializer for Lesson model
    """
    group_name = serializers.CharField(source='group.name', read_only=True)
    group_details = GroupListSerializer(source='group', read_only=True)
    room_name = serializers.CharField(source='room.name', read_only=True)
    room_details = RoomSerializer(source='room', read_only=True)
    weekday_display = serializers.CharField(source='get_weekday_display', read_only=True)
    duration_hours = serializers.ReadOnlyField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Lesson
        fields = [
            'id', 'group', 'group_name', 'group_details', 'room',
            'room_name', 'room_details', 'weekday', 'weekday_display',
            'start_time', 'end_time', 'duration_hours', 'is_active',
            'created_at', 'created_by_name'
        ]
        read_only_fields = ['created_at']


class LessonCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating lessons
    """
    class Meta:
        model = Lesson
        fields = [
            'group', 'room', 'weekday', 'start_time', 'end_time', 'is_active'
        ]
    
    def validate(self, attrs):
        """
        Validate lesson data
        """
        if attrs['start_time'] >= attrs['end_time']:
            raise serializers.ValidationError("Start time must be before end time")
        
        # Check for room conflicts
        group = attrs['group']
        room = attrs['room']
        weekday = attrs['weekday']
        start_time = attrs['start_time']
        end_time = attrs['end_time']
        
        conflicting_lessons = Lesson.objects.filter(
            room=room,
            weekday=weekday,
            is_active=True
        )
        
        # Exclude current lesson if updating
        if self.instance:
            conflicting_lessons = conflicting_lessons.exclude(pk=self.instance.pk)
        
        for lesson in conflicting_lessons:
            if (start_time < lesson.end_time and end_time > lesson.start_time):
                raise serializers.ValidationError(
                    f"Room {room.name} is already booked on {dict(Lesson.WEEKDAY_CHOICES)[weekday]} "
                    f"from {lesson.start_time} to {lesson.end_time}"
                )
        
        return attrs


class CalendarOverrideSerializer(serializers.ModelSerializer):
    """
    Serializer for CalendarOverride model
    """
    group_name = serializers.CharField(source='group.name', read_only=True)
    group_details = GroupListSerializer(source='group', read_only=True)
    room_name = serializers.CharField(source='room.name', read_only=True)
    room_details = RoomSerializer(source='room', read_only=True)
    duration_hours = serializers.ReadOnlyField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = CalendarOverride
        fields = [
            'id', 'date', 'group', 'group_name', 'group_details',
            'room', 'room_name', 'room_details', 'is_canceled',
            'start_time', 'end_time', 'duration_hours', 'note',
            'created_at', 'created_by_name'
        ]
        read_only_fields = ['created_at']


class CalendarOverrideCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating calendar overrides
    """
    class Meta:
        model = CalendarOverride
        fields = [
            'date', 'group', 'room', 'is_canceled',
            'start_time', 'end_time', 'note'
        ]
    
    def validate(self, attrs):
        """
        Validate calendar override data
        """
        if attrs['date'] < timezone.now().date():
            raise serializers.ValidationError("Cannot create override for past dates")
        
        if not attrs['is_canceled']:
            if not attrs.get('start_time') or not attrs.get('end_time'):
                raise serializers.ValidationError("Start time and end time are required for rescheduled lessons")
            
            if attrs['start_time'] >= attrs['end_time']:
                raise serializers.ValidationError("Start time must be before end time")
            
            if not attrs.get('room'):
                raise serializers.ValidationError("Room is required for rescheduled lessons")
        
        return attrs


class WeeklyScheduleSerializer(serializers.Serializer):
    """
    Serializer for weekly schedule view
    """
    group_id = serializers.IntegerField()
    group_name = serializers.CharField()
    lessons = LessonSerializer(many=True)
    overrides = CalendarOverrideSerializer(many=True)
