import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from .models import EmployeeProfile, StudentProfile

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def superadmin_user():
    return User.objects.create_user(
        username='superadmin',
        email='superadmin@test.com',
        password='testpass123',
        role=User.SUPER_ADMIN,
        phone='+998901234567',
        first_name='Super',
        last_name='Admin'
    )


@pytest.fixture
def teacher_user():
    return User.objects.create_user(
        username='teacher1',
        email='teacher@test.com',
        password='testpass123',
        role=User.TEACHER,
        phone='+998901234568',
        first_name='John',
        last_name='Teacher'
    )


@pytest.fixture
def student_user():
    return User.objects.create_user(
        username='student1',
        email='student@test.com',
        password='testpass123',
        role=User.STUDENT,
        phone='+998901234569',
        first_name='Jane',
        last_name='Student'
    )


@pytest.mark.django_db
class TestUserModel:
    def test_user_creation(self):
        user = User.objects.create_user(
            username='testuser',
            email='test@test.com',
            password='testpass123',
            role=User.TEACHER,
            phone='+998901234567'
        )
        assert user.username == 'testuser'
        assert user.role == User.TEACHER
        assert user.is_teacher
        assert not user.is_student

    def test_profile_creation_signal(self, student_user):
        # Profile should be created automatically
        assert hasattr(student_user, 'student_profile')
        assert student_user.student_profile is not None

    def test_employee_profile_creation(self, teacher_user):
        assert hasattr(teacher_user, 'employee_profile')
        assert teacher_user.employee_profile is not None


@pytest.mark.django_db
class TestAuthentication:
    def test_login_success(self, api_client, superadmin_user):
        url = reverse('token_obtain_pair')
        data = {
            'username': 'superadmin',
            'password': 'testpass123'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data
        assert 'refresh' in response.data
        assert 'user' in response.data

    def test_login_invalid_credentials(self, api_client):
        url = reverse('token_obtain_pair')
        data = {
            'username': 'invalid',
            'password': 'invalid'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_token_refresh(self, api_client, superadmin_user):
        # Get tokens
        login_url = reverse('token_obtain_pair')
        login_data = {
            'username': 'superadmin',
            'password': 'testpass123'
        }
        login_response = api_client.post(login_url, login_data)
        refresh_token = login_response.data['refresh']
        
        # Refresh token
        refresh_url = reverse('token_refresh')
        refresh_data = {'refresh': refresh_token}
        response = api_client.post(refresh_url, refresh_data)
        assert response.status_code == status.HTTP_200_OK
        assert 'access' in response.data


@pytest.mark.django_db
class TestUserViews:
    def test_user_list_authenticated(self, api_client, superadmin_user):
        api_client.force_authenticate(user=superadmin_user)
        url = reverse('user_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK

    def test_user_list_unauthenticated(self, api_client):
        url = reverse('user_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_create_user_superadmin(self, api_client, superadmin_user):
        api_client.force_authenticate(user=superadmin_user)
        url = reverse('user_list_create')
        data = {
            'username': 'newuser',
            'email': 'newuser@test.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'role': User.TEACHER,
            'phone': '+998901234570',
            'first_name': 'New',
            'last_name': 'User'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED

    def test_create_user_non_superadmin(self, api_client, teacher_user):
        api_client.force_authenticate(user=teacher_user)
        url = reverse('user_list_create')
        data = {
            'username': 'newuser',
            'email': 'newuser@test.com',
            'password': 'testpass123',
            'password_confirm': 'testpass123',
            'role': User.TEACHER,
            'phone': '+998901234570'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_current_user(self, api_client, teacher_user):
        api_client.force_authenticate(user=teacher_user)
        url = reverse('current_user')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == 'teacher1'

    def test_change_password(self, api_client, teacher_user):
        api_client.force_authenticate(user=teacher_user)
        url = reverse('change_password')
        data = {
            'old_password': 'testpass123',
            'new_password': 'newpass123',
            'new_password_confirm': 'newpass123'
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
class TestPermissions:
    def test_superadmin_can_create_users(self, api_client, superadmin_user):
        api_client.force_authenticate(user=superadmin_user)
        url = reverse('user_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK

    def test_users_by_role_filter(self, api_client, superadmin_user, teacher_user, student_user):
        api_client.force_authenticate(user=superadmin_user)
        url = reverse('users_by_role')
        response = api_client.get(url, {'role': User.TEACHER})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]['role'] == User.TEACHER
