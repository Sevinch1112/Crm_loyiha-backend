from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from .models import Room, RoomBooking
from .serializers import (
    RoomSerializer,
    RoomCreateUpdateSerializer,
    RoomBookingSerializer,
    RoomBookingCreateUpdateSerializer,
    RoomAvailabilitySerializer
)
from apps.core.permissions import IsAdminOrReadOnly
from apps.core.mixins import AuditableViewSetMixin


class RoomListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all rooms or create a new room
    """
    queryset = Room.objects.all()
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_active', 'capacity']
    search_fields = ['name', 'location']
    ordering_fields = ['name', 'capacity', 'created_at']
    ordering = ['name']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return RoomCreateUpdateSerializer
        return RoomSerializer


class RoomDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a room
    """
    queryset = Room.objects.all()
    permission_classes = [IsAdminOrReadOnly]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return RoomCreateUpdateSerializer
        return RoomSerializer


class RoomBookingListCreateView(AuditableViewSetMixin, generics.ListCreateAPIView):
    """
    List all room bookings or create a new booking
    """
    queryset = RoomBooking.objects.all().select_related('room', 'group')
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['room', 'status', 'date', 'group']
    search_fields = ['room__name', 'group__name', 'note']
    ordering_fields = ['date', 'start_time', 'created_at']
    ordering = ['date', 'start_time']
    
    def get_serializer_class(self):
        if self.request.method == 'POST':
            return RoomBookingCreateUpdateSerializer
        return RoomBookingSerializer


class RoomBookingDetailView(AuditableViewSetMixin, generics.RetrieveUpdateDestroyAPIView):
    """
    Retrieve, update or delete a room booking
    """
    queryset = RoomBooking.objects.all().select_related('room', 'group')
    permission_classes = [IsAdminOrReadOnly]
    
    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return RoomBookingCreateUpdateSerializer
        return RoomBookingSerializer


@extend_schema(
    request=RoomAvailabilitySerializer,
    responses={200: {'type': 'object', 'properties': {
        'available': {'type': 'boolean'},
        'message': {'type': 'string'}
    }}}
)
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def check_room_availability(request):
    """
    Check if a room is available for a specific time slot
    """
    serializer = RoomAvailabilitySerializer(data=request.data)
    if serializer.is_valid():
        room_id = serializer.validated_data['room_id']
        date = serializer.validated_data['date']
        start_time = serializer.validated_data['start_time']
        end_time = serializer.validated_data['end_time']
        
        try:
            room = Room.objects.get(id=room_id, is_active=True)
        except Room.DoesNotExist:
            return Response(
                {'error': 'Room not found or inactive'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        available = room.is_available(date, start_time, end_time)
        
        return Response({
            'available': available,
            'message': 'Room is available' if available else 'Room is not available for this time slot'
        })
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@extend_schema(
    responses={200: RoomSerializer(many=True)}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def available_rooms(request):
    """
    Get list of available rooms for a specific date and time
    """
    date = request.query_params.get('date')
    start_time = request.query_params.get('start_time')
    end_time = request.query_params.get('end_time')
    
    if not all([date, start_time, end_time]):
        return Response(
            {'error': 'date, start_time, and end_time parameters are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        from datetime import datetime
        date_obj = datetime.strptime(date, '%Y-%m-%d').date()
        start_time_obj = datetime.strptime(start_time, '%H:%M').time()
        end_time_obj = datetime.strptime(end_time, '%H:%M').time()
    except ValueError:
        return Response(
            {'error': 'Invalid date or time format'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    available_rooms = []
    for room in Room.objects.filter(is_active=True):
        if room.is_available(date_obj, start_time_obj, end_time_obj):
            available_rooms.append(room)
    
    serializer = RoomSerializer(available_rooms, many=True)
    return Response(serializer.data)


@extend_schema(
    responses={200: {'type': 'object', 'properties': {
        'total_rooms': {'type': 'integer'},
        'active_rooms': {'type': 'integer'},
        'total_bookings_today': {'type': 'integer'},
        'rooms_in_use_now': {'type': 'integer'}
    }}}
)
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def room_statistics(request):
    """
    Get room statistics
    """
    today = timezone.now().date()
    current_time = timezone.now().time()
    
    total_rooms = Room.objects.count()
    active_rooms = Room.objects.filter(is_active=True).count()
    total_bookings_today = RoomBooking.objects.filter(date=today).count()
    
    # Rooms currently in use
    rooms_in_use = RoomBooking.objects.filter(
        date=today,
        start_time__lte=current_time,
        end_time__gte=current_time,
        status='confirmed'
    ).count()
    
    return Response({
        'total_rooms': total_rooms,
        'active_rooms': active_rooms,
        'total_bookings_today': total_bookings_today,
        'rooms_in_use_now': rooms_in_use
    })
