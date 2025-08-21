from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import User, EmployeeProfile, StudentProfile
from apps.core.utils import mask_phone_number


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT token serializer with additional user info
    """
    def validate(self, attrs):
        data = super().validate(attrs)
        
        # Add custom claims
        data['user'] = {
            'id': self.user.id,
            'username': self.user.username,
            'email': self.user.email,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'role': self.user.role,
            'phone': mask_phone_number(self.user.phone),
        }
        
        return data


class EmployeeProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for employee profiles
    """
    class Meta:
        model = EmployeeProfile
        fields = [
            'position', 'passport_series', 'passport_number',
            'passport_issued_by', 'passport_issued_date', 'address',
            'birth_date', 'hire_date', 'salary'
        ]
        extra_kwargs = {
            'salary': {'write_only': True}  # Hide salary from read operations
        }


class StudentProfileSerializer(serializers.ModelSerializer):
    """
    Serializer for student profiles
    """
    avatar_url = serializers.SerializerMethodField()
    
    class Meta:
        model = StudentProfile
        fields = [
            'parent_name', 'parent_phone', 'address', 'birth_date',
            'avatar', 'avatar_url', 'emergency_contact', 'emergency_phone',
            'medical_info'
        ]
    
    def get_avatar_url(self, obj):
        if obj.avatar:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.avatar.url)
        return None


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model
    """
    employee_profile = EmployeeProfileSerializer(read_only=True)
    student_profile = StudentProfileSerializer(read_only=True)
    phone_masked = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'phone_masked', 'is_active', 'date_joined',
            'employee_profile', 'student_profile'
        ]
        extra_kwargs = {
            'phone': {'write_only': True}  # Hide real phone number
        }
    
    def get_phone_masked(self, obj):
        return mask_phone_number(obj.phone)


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating new users
    """
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'role', 'phone', 'password', 'password_confirm'
        ]
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Passwords don't match")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        
        return user


class UserUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for updating user information
    """
    employee_profile = EmployeeProfileSerializer(required=False)
    student_profile = StudentProfileSerializer(required=False)
    
    class Meta:
        model = User
        fields = [
            'email', 'first_name', 'last_name', 'phone',
            'employee_profile', 'student_profile'
        ]
    
    def update(self, instance, validated_data):
        # Handle profile updates
        employee_profile_data = validated_data.pop('employee_profile', None)
        student_profile_data = validated_data.pop('student_profile', None)
        
        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update appropriate profile
        if employee_profile_data and hasattr(instance, 'employee_profile'):
            profile_serializer = EmployeeProfileSerializer(
                instance.employee_profile,
                data=employee_profile_data,
                partial=True
            )
            if profile_serializer.is_valid():
                profile_serializer.save()
        
        if student_profile_data and hasattr(instance, 'student_profile'):
            profile_serializer = StudentProfileSerializer(
                instance.student_profile,
                data=student_profile_data,
                partial=True,
                context=self.context
            )
            if profile_serializer.is_valid():
                profile_serializer.save()
        
        return instance


class PasswordChangeSerializer(serializers.Serializer):
    """
    Serializer for changing password
    """
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(required=True)
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError("New passwords don't match")
        return attrs
    
    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Old password is incorrect")
        return value
