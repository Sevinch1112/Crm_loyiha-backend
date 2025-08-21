import pytest
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from .models import StudentDocument, StudentNote, StudentProgress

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
def student_user():
    return User.objects.create_user(
        username='student',
        email='student@test.com',
        password='testpass123',
        role=User.STUDENT,
        phone='+998901234568'
    )


@pytest.mark.django_db
class TestStudentViews:
    def test_student_list(self, api_client, admin_user, student_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('student_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1

    def test_create_student(self, api_client, admin_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('student_list_create')
        data = {
            'username': 'newstudent',
            'email': 'newstudent@test.com',
            'first_name': 'New',
            'last_name': 'Student',
            'phone': '+998901234570',
            'password': 'testpass123',
            'student_profile': {
                'parent_name': 'Parent Name',
                'parent_phone': '+998901234571',
                'address': 'Test Address',
                'birth_date': '2000-01-01'
            }
        }
        response = api_client.post(url, data, format='json')
        assert response.status_code == status.HTTP_201_CREATED
        assert User.objects.filter(username='newstudent', role=User.STUDENT).exists()

    def test_student_detail(self, api_client, admin_user, student_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('student_detail', kwargs={'pk': student_user.pk})
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == student_user.username

    def test_my_profile_endpoint(self, api_client, student_user):
        api_client.force_authenticate(user=student_user)
        url = reverse('student_my_profile')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert response.data['username'] == student_user.username

    def test_student_statistics(self, api_client, admin_user, student_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('student_statistics')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert 'total_students' in response.data
        assert 'active_students' in response.data


@pytest.mark.django_db
class TestStudentDocuments:
    def test_create_document(self, api_client, admin_user, student_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('student_document_list_create')
        
        # Create a simple text file for testing
        from django.core.files.uploadedfile import SimpleUploadedFile
        test_file = SimpleUploadedFile("test.txt", b"test content", content_type="text/plain")
        
        data = {
            'student': student_user.id,
            'document_type': 'passport',
            'title': 'Test Document',
            'file': test_file,
            'description': 'Test description'
        }
        response = api_client.post(url, data, format='multipart')
        assert response.status_code == status.HTTP_201_CREATED
        assert StudentDocument.objects.filter(title='Test Document').exists()


@pytest.mark.django_db
class TestStudentNotes:
    def test_create_note(self, api_client, admin_user, student_user):
        api_client.force_authenticate(user=admin_user)
        url = reverse('student_note_list_create')
        data = {
            'student': student_user.id,
            'note_type': 'general',
            'title': 'Test Note',
            'content': 'This is a test note',
            'is_important': True
        }
        response = api_client.post(url, data)
        assert response.status_code == status.HTTP_201_CREATED
        assert StudentNote.objects.filter(title='Test Note').exists()

    def test_student_can_view_own_notes(self, api_client, student_user):
        # Create a note for the student
        StudentNote.objects.create(
            student=student_user,
            title='Student Note',
            content='Note content'
        )
        
        api_client.force_authenticate(user=student_user)
        url = reverse('student_note_list_create')
        response = api_client.get(url)
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data['results']) == 1
