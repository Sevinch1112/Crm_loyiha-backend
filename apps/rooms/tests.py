import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from datetime import date, time, timedelta
from django.utils import timezone
from .models import Room, RoomBooking

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def admin_user():
    return User.objects.create_user(
        username='admin',
        email='admin@test.com',
        password='testpass123',
        role=User.ADMINISTRATOR,
        phone='+998901234567'
    )


@pytest.fixture
def sample_room():
    return Room.objects.create(
        name='Room A1',
        capacity=20,
        location='First Floor'
    )


@pytest.fixture
def sample_booking(sample_room):
    tomorrow = timezone.now().date() + timedelta(days=1)
    return RoomBooking.objects.create(
        room=sample_room,
        date=tomorrow,
        start_time=time(9, 0),
        end_time=time(11, 0),
        status='confirmed'
    )


@pytest.mark.django_db
class TestRoomModel:
    def test_room_creation(self):
        room = Room.objects.create(
            name='Room B1',
            capacity=25,
            location='Second Floor'
        )
        assert room.name == 'Room B1'
        assert room.capacity == 25
        assert str(room) == 'Room B1 (capacity: 25)'

    def test_room_availability_check(self, sample_room):
        tomorrow = timezone.now().date() + timedelta(days=1)
        
        # Room should be available initially
        assert sample_room.is_available(
            tomorrow, time(9, 0), time(11, 0)
        )
        
        # Create a booking
        RoomBooking.objects.create(
            room=sample_room,
            date=tomorrow,
            start_time=time(9, 0),
            end_time=time(11, 0),
            status='confirmed'
        )
        
        # Room should not be available for overlapping time
        assert not sample_room.is_available(
            tomorrow, time(10, 0), time(12, 0)
        )
        
        # Room should be available for non-overlapping time
        assert sample_room.is_available(
            tomorrow, time(14, 0), time(16, 0)
        )


@pytest.mark.django_db
class TestRoomBookingModel:
    def test_booking_creation(self, sample_room):
        tomorrow = timezone.now().date() + timedelta(days=1)
        booking = RoomBooking.objects.create(
            room=sample_room,
            date=tomorrow,
            start_time=time(9, 0),
            end_time=time(11, 0),
            status='confirmed'
        )
        assert booking.duration_hours == 2.0
        assert not booking.is_past

    def test_booking_validation_past_date(self, sample_room):
        yesterday = timezone.now().date() - timedelta(days=1)
        with pytest.raises(Exception):  # ValidationError
            booking = RoomBooking(
                room=sample_room,
                date=yesterday,
                start_time=time(9, 0),
                end_time=time(11, 0)
            )
            booking.clean()

    def test_booking_validation_time_order(self, sample_room):
        tomorrow = timezone.now().date() + timedelta(days=1)
        with pytest.raises(Exception):  # ValidationError
            booking = RoomBooking(
                room=sample_room,
                date=tomorrow,
                start_time=time(11, 0),
                end_time=time(9, 0)  # End before start
            )
            booking.clean()


@pytest.mark.django_db
class TestRoomViews:
    def test_room_list(self, api_client, admin_user, sample_room):
        api_client.force_authenticate(user=admin_user)
        url = reverse('room_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_create_room(self, api_client, admin_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('room_list_create')
        data = {
            'name': 'Room C1',
            'capacity': 30,
            'location': 'Third Floor'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Room.objects.filter(name='Room C1').exists()

    def test_room_booking_list(self, api_client, admin_user, sample_booking):
        api_client.force_authenticate(user=admin_user)
        url = reverse('room_booking_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_check_room_availability(self, api_client, admin_user, sample_room):
        api_client.force_authenticate(user=admin_user)
        url = reverse('check_room_availability')
        tomorrow = timezone.now().date() + timedelta(days=1)
        data = {
            'room_id': sample_room.id,
            'date': tomorrow.strftime('%Y-%m-%d'),
            'start_time': '09:00',
            'end_time': '11:00'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['available'] is True

    def test_available_rooms_endpoint(self, api_client, admin_user, sample_room):
        api_client.force_authenticate(user=admin_user)
        url = reverse('available_rooms')
        tomorrow = timezone.now().date() + timedelta(days=1)
        params = {
            'date': tomorrow.strftime('%Y-%m-%d'),
            'start_time': '14:00',
            'end_time': '16:00'
        }
        response = api_client.get(url, params)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1

    def test_room_statistics(self, api_client, admin_user, sample_room):
        api_client.force_authenticate(user=admin_user)
        url = reverse('room_statistics')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert 'total_rooms' in response.data
        assert 'active_rooms' in response.data
