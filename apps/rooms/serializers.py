from rest_framework import serializers
from django.utils import timezone
from .models import Room, RoomBooking


class RoomSerializer(serializers.ModelSerializer):
    """
    Serializer for Room model
    """
    current_bookings_count = serializers.ReadOnlyField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Room
        fields = [
            'id', 'name', 'capacity', 'location', 'is_active',
            'current_bookings_count', 'created_at', 'updated_at',
            'created_by_name'
        ]
        read_only_fields = ['created_at', 'updated_at']


class RoomCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating rooms
    """
    class Meta:
        model = Room
        fields = ['name', 'capacity', 'location', 'is_active']
    
    def validate_capacity(self, value):
        if value <= 0:
            raise serializers.ValidationError("Capacity must be greater than 0")
        if value > 100:  # Reasonable limit
            raise serializers.ValidationError("Capacity cannot exceed 100")
        return value


class RoomBookingSerializer(serializers.ModelSerializer):
    """
    Serializer for RoomBooking model
    """
    room_name = serializers.CharField(source='room.name', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    duration_hours = serializers.ReadOnlyField()
    is_past = serializers.ReadOnlyField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = RoomBooking
        fields = [
            'id', 'room', 'room_name', 'date', 'start_time', 'end_time',
            'group', 'group_name', 'status', 'note', 'duration_hours',
            'is_past', 'created_at', 'created_by_name'
        ]
        read_only_fields = ['created_at', 'updated_at']


class RoomBookingCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating room bookings
    """
    class Meta:
        model = RoomBooking
        fields = [
            'room', 'date', 'start_time', 'end_time',
            'group', 'status', 'note'
        ]
    
    def validate(self, attrs):
        """
        Validate booking constraints
        """
        room = attrs.get('room')
        date = attrs.get('date')
        start_time = attrs.get('start_time')
        end_time = attrs.get('end_time')
        
        # Basic time validation
        if start_time >= end_time:
            raise serializers.ValidationError("Start time must be before end time")
        
        # Past date validation
        if date < timezone.now().date():
            raise serializers.ValidationError("Cannot book room for past dates")
        
        # Room availability validation
        exclude_booking = self.instance if self.instance else None
        if not room.is_available(date, start_time, end_time, exclude_booking):
            raise serializers.ValidationError(
                f"Room {room.name} is not available for the selected time slot"
            )
        
        return attrs


class RoomAvailabilitySerializer(serializers.Serializer):
    """
    Serializer for checking room availability
    """
    room_id = serializers.IntegerField()
    date = serializers.DateField()
    start_time = serializers.TimeField()
    end_time = serializers.TimeField()
    
    def validate(self, attrs):
        if attrs['start_time'] >= attrs['end_time']:
            raise serializers.ValidationError("Start time must be before end time")
        
        if attrs['date'] < timezone.now().date():
            raise serializers.ValidationError("Cannot check availability for past dates")
        
        return attrs
