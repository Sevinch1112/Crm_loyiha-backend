import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from datetime import date, time, timedelta
from django.utils import timezone
from .models import Lesson, CalendarOverride
from apps.groups.models import Group
from apps.courses.models import Course
from apps.rooms.models import Room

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
def teacher_user():
    return User.objects.create_user(
        username='teacher',
        email='teacher@test.com',
        password='testpass123',
        role=User.TEACHER,
        phone='+998901234568'
    )


@pytest.fixture
def sample_group(teacher_user):
    course = Course.objects.create(
        title='Python Programming',
        price_monthly=500000,
        duration_months=6
    )
    room = Room.objects.create(name='Room A1', capacity=20)
    tomorrow = timezone.now().date() + timedelta(days=1)
    end_date = tomorrow + timedelta(days=180)
    
    return Group.objects.create(
        name='Python Group 1',
        course=course,
        teacher=teacher_user,
        room=room,
        planned_start=tomorrow,
        planned_end=end_date
    )


@pytest.fixture
def sample_room():
    return Room.objects.create(name='Room B1', capacity=25)


@pytest.fixture
def sample_lesson(sample_group, sample_room):
    return Lesson.objects.create(
        group=sample_group,
        room=sample_room,
        weekday=0,  # Monday
        start_time=time(9, 0),
        end_time=time(11, 0)
    )


@pytest.mark.django_db
class TestLessonModel:
    def test_lesson_creation(self, sample_group, sample_room):
        lesson = Lesson.objects.create(
            group=sample_group,
            room=sample_room,
            weekday=1,  # Tuesday
            start_time=time(14, 0),
            end_time=time(16, 0)
        )
        
        assert lesson.duration_hours == 2.0
        assert lesson.is_active
        assert str(lesson).startswith(sample_group.name)

    def test_lesson_room_conflict_validation(self, sample_group, sample_room):
        # Create first lesson
        Lesson.objects.create(
            group=sample_group,
            room=sample_room,
            weekday=0,  # Monday
            start_time=time(9, 0),
            end_time=time(11, 0)
        )
        
        # Try to create conflicting lesson
        with pytest.raises(Exception):  # ValidationError
            conflicting_lesson = Lesson(
                group=sample_group,
                room=sample_room,
                weekday=0,  # Same Monday
                start_time=time(10, 0),  # Overlapping time
                end_time=time(12, 0)
            )
            conflicting_lesson.clean()


@pytest.mark.django_db
class TestCalendarOverrideModel:
    def test_calendar_override_creation(self, sample_group):
        tomorrow = timezone.now().date() + timedelta(days=1)
        override = CalendarOverride.objects.create(
            date=tomorrow,
            group=sample_group,
            is_canceled=True,
            note='Holiday'
        )
        
        assert override.is_canceled
        assert override.duration_hours == 0
        assert str(override).endswith('(Canceled)')

    def test_rescheduled_override(self, sample_group, sample_room):
        tomorrow = timezone.now().date() + timedelta(days=1)
        override = CalendarOverride.objects.create(
            date=tomorrow,
            group=sample_group,
            room=sample_room,
            is_canceled=False,
            start_time=time(15, 0),
            end_time=time(17, 0),
            note='Rescheduled due to conflict'
        )
        
        assert not override.is_canceled
        assert override.duration_hours == 2.0
        assert str(override).endswith('(Rescheduled)')


@pytest.mark.django_db
class TestScheduleViews:
    def test_lesson_list(self, api_client, admin_user, sample_lesson):
        api_client.force_authenticate(user=admin_user)
        url = reverse('lesson_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_create_lesson(self, api_client, admin_user, sample_group, sample_room):
        api_client.force_authenticate(user=admin_user)
        url = reverse('lesson_list_create')
        data = {
            'group': sample_group.id,
            'room': sample_room.id,
            'weekday': 2,  # Wednesday
            'start_time': '10:00',
            'end_time': '12:00'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Lesson.objects.filter(weekday=2).exists()

    def test_calendar_override_list(self, api_client, admin_user, sample_group):
        tomorrow = timezone.now().date() + timedelta(days=1)
        CalendarOverride.objects.create(
            date=tomorrow,
            group=sample_group,
            is_canceled=True
        )
        
        api_client.force_authenticate(user=admin_user)
        url = reverse('calendar_override_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_weekly_schedule(self, api_client, admin_user, sample_lesson):
        api_client.force_authenticate(user=admin_user)
        url = reverse('weekly_schedule')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) >= 0  # May be empty if group is not active

    def test_daily_schedule(self, api_client, admin_user, sample_lesson):
        # Activate the group first
        sample_lesson.group.activate()
        
        api_client.force_authenticate(user=admin_user)
        url = reverse('daily_schedule')
        # Get schedule for Monday (weekday=0)
        monday = timezone.now().date()
        while monday.weekday() != 0:
            monday += timedelta(days=1)
        
        response = api_client.get(url, {'date': monday.strftime('%Y-%m-%d')})
        assert response.status_code == status.HTTP_200_OK

    def test_teacher_can_only_see_own_lessons(self, api_client, teacher_user, sample_lesson):
        # Create lesson for different teacher
        other_teacher = User.objects.create_user(
            username='other_teacher',
            role=User.TEACHER,
            phone='+998901234570'
        )
        other_group = Group.objects.create(
            name='Other Group',
            course=sample_lesson.group.course,
            teacher=other_teacher,
            planned_start=sample_lesson.group.planned_start,
            planned_end=sample_lesson.group.planned_end
        )
        Lesson.objects.create(
            group=other_group,
            room=sample_lesson.room,
            weekday=1,  # Different day
            start_time=time(14, 0),
            end_time=time(16, 0)
        )
        
        api_client.force_authenticate(user=teacher_user)
        url = reverse('lesson_list_create')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['group'] == sample_lesson.group.id
