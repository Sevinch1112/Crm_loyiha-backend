import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from .models import Course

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
def sample_course():
    return Course.objects.create(
        title='Python Programming',
        description='Learn Python from basics to advanced',
        price_monthly=500000,
        duration_months=6
    )


@pytest.mark.django_db
class TestCourseModel:
    def test_course_creation(self):
        course = Course.objects.create(
            title='Django Web Development',
            description='Build web apps with Django',
            price_monthly=600000,
            duration_months=8
        )
        assert course.title == 'Django Web Development'
        assert course.slug == 'django-web-development'
        assert course.total_price == 4800000

    def test_course_str_representation(self, sample_course):
        assert str(sample_course) == 'Python Programming'


@pytest.mark.django_db
class TestCourseViews:
    def test_course_list_authenticated(self, api_client, admin_user, sample_course):
        api_client.force_authenticate(user=admin_user)
        url = reverse('course_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_course_list_unauthenticated(self, api_client, sample_course):
        url = reverse('course_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_create_course_admin(self, api_client, admin_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('course_list_create')
        data = {
            'title': 'React Development',
            'description': 'Learn React.js',
            'price_monthly': 700000,
            'duration_months': 4
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert Course.objects.filter(title='React Development').exists()

    def test_create_course_teacher_forbidden(self, api_client, teacher_user):
        api_client.force_authenticate(user=teacher_user)
        url = reverse('course_list_create')
        data = {
            'title': 'React Development',
            'description': 'Learn React.js',
            'price_monthly': 700000,
            'duration_months': 4
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_403_FORBIDDEN

    def test_course_detail_view(self, api_client, admin_user, sample_course):
        api_client.force_authenticate(user=admin_user)
        url = reverse('course_detail', kwargs={'slug': sample_course.slug})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['title'] == sample_course.title

    def test_active_courses_endpoint(self, api_client, admin_user, sample_course):
        api_client.force_authenticate(user=admin_user)
        url = reverse('active_courses')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1

    def test_course_statistics(self, api_client, admin_user, sample_course):
        api_client.force_authenticate(user=admin_user)
        url = reverse('course_statistics')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert 'total_courses' in response.data
        assert 'active_courses' in response.data
