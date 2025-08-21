import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from datetime import date, timedelta
from django.utils import timezone
from .models import Group, GroupStudent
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
def student_user():
    return User.objects.create_user(
        username='student',
        email='student@test.com',
        password='testpass123',
        role=User.STUDENT,
        phone='+998901234569'
    )


@pytest.fixture
def sample_course():
    return Course.objects.create(
        title='Python Programming',
        price_monthly=500000,
        duration_months=6
    )


@pytest.fixture
def sample_room():
    return Room.objects.create(
        name='Room A1',
        capacity=20
    )


@pytest.fixture
def sample_group(sample_course, teacher_user, sample_room):
    tomorrow = timezone.now().date() + timedelta(days=1)
    end_date = tomorrow + timedelta(days=180)
    return Group.objects.create(
        name='Python Group 1',
        course=sample_course,
        teacher=teacher_user,
        room=sample_room,
        planned_start=tomorrow,
        planned_end=end_date,
        max_students=15
    )


@pytest.mark.django_db
class TestGroupModel:
    def test_group_creation(self, sample_course, teacher_user, sample_room):
        tomorrow = timezone.now().date() + timedelta(days=1)
        end_date = tomorrow + timedelta(days=180)
        
        group = Group.objects.create(
            name='Test Group',
            course=sample_course,
            teacher=teacher_user,
            room=sample_room,
            planned_start=tomorrow,
            planned_end=end_date
        )
        
        assert group.name == 'Test Group'
        assert group.status == 'planning'
        assert group.current_students_count == 0
        assert group.available_spots == 15

    def test_group_activation(self, sample_group):
        assert sample_group.status == 'planning'
        sample_group.activate()
        assert sample_group.status == 'active'
        assert sample_group.actual_start is not None

    def test_group_completion(self, sample_group):
        sample_group.activate()
        sample_group.complete()
        assert sample_group.status == 'completed'
        assert sample_group.actual_end is not None


@pytest.mark.django_db
class TestGroupStudentModel:
    def test_add_student_to_group(self, sample_group, student_user):
        group_student = GroupStudent.objects.create(
            group=sample_group,
            student=student_user
        )
        
        assert group_student.is_active
        assert sample_group.current_students_count == 1
        assert sample_group.available_spots == 14

    def test_remove_student_from_group(self, sample_group, student_user):
        group_student = GroupStudent.objects.create(
            group=sample_group,
            student=student_user
        )
        
        group_student.leave_group()
        assert not group_student.is_active
        assert group_student.left_at is not None


@pytest.mark.django_db
class TestGroupViews:
    def test_group_list(self, api_client, admin_user, sample_group):
        api_client.force_authenticate(user=admin_user)
        url = reverse('group_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_create_group(self, api_client, admin_user, sample_course, teacher_user, sample_room):
        api_client.force_authenticate(user=admin_user)
        url = reverse('group_list_create')
        tomorrow = timezone.now().date() + timedelta(days=1)
        end_date = tomorrow + timedelta(days=180)
        
        data = {
            'name': 'New Group',
            'course': sample_course.id,
            'teacher': teacher_user.id,
            'room': sample_room.id,
            'planned_start': tomorrow.strftime('%Y-%m-%d'),
            'planned_end': end_date.strftime('%Y-%m-%d'),
            'max_students': 20
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Group.objects.filter(name='New Group').exists()

    def test_teacher_can_only_see_own_groups(self, api_client, teacher_user, sample_group):
        # Create another group with different teacher
        other_teacher = User.objects.create_user(
            username='other_teacher',
            role=User.TEACHER,
            phone='+998901234570'
        )
        other_group = Group.objects.create(
            name='Other Group',
            course=sample_group.course,
            teacher=other_teacher,
            planned_start=sample_group.planned_start,
            planned_end=sample_group.planned_end
        )
        
        api_client.force_authenticate(user=teacher_user)
        url = reverse('group_list_create')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['name'] == sample_group.name

    def test_activate_group(self, api_client, admin_user, sample_group):
        api_client.force_authenticate(user=admin_user)
        url = reverse('activate_group', kwargs={'pk': sample_group.pk})
        response = api_client.post(url)
        
        assert response.status_code == status.HTTP_200_OK
        sample_group.refresh_from_db()
        assert sample_group.status == 'active'

    def test_my_groups_endpoint(self, api_client, teacher_user, sample_group):
        api_client.force_authenticate(user=teacher_user)
        url = reverse('my_groups')
        response = api_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['name'] == sample_group.name
