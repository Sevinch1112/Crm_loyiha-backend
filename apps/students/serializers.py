from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import StudentDocument, StudentNote, StudentProgress
from apps.accounts.serializers import UserSerializer, StudentProfileSerializer
from apps.groups.serializers import GroupListSerializer

User = get_user_model()


class StudentDocumentSerializer(serializers.ModelSerializer):
    """
    Serializer for StudentDocument model
    """
    file_url = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = StudentDocument
        fields = [
            'id', 'student', 'document_type', 'title', 'file',
            'file_url', 'file_size', 'description', 'created_at',
            'created_by_name'
        ]
        read_only_fields = ['created_at']
    
    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
        return None
    
    def get_file_size(self, obj):
        if obj.file:
            return obj.file.size
        return None


class StudentNoteSerializer(serializers.ModelSerializer):
    """
    Serializer for StudentNote model
    """
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = StudentNote
        fields = [
            'id', 'student', 'note_type', 'title', 'content',
            'is_important', 'created_at', 'created_by_name'
        ]
        read_only_fields = ['created_at']


class StudentProgressSerializer(serializers.ModelSerializer):
    """
    Serializer for StudentProgress model
    """
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    group_name = serializers.CharField(source='group.name', read_only=True)
    group_details = GroupListSerializer(source='group', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = StudentProgress
        fields = [
            'id', 'student', 'student_name', 'group', 'group_name',
            'group_details', 'month', 'attendance_percentage',
            'average_score', 'teacher_comment', 'created_at',
            'created_by_name'
        ]
        read_only_fields = ['created_at']


class StudentDetailSerializer(UserSerializer):
    """
    Detailed serializer for student with related data
    """
    documents = StudentDocumentSerializer(many=True, read_only=True)
    notes = StudentNoteSerializer(many=True, read_only=True)
    progress_records = StudentProgressSerializer(many=True, read_only=True)
    current_groups = serializers.SerializerMethodField()
    total_debt = serializers.SerializerMethodField()
    
    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + [
            'documents', 'notes', 'progress_records',
            'current_groups', 'total_debt'
        ]
    
    def get_current_groups(self, obj):
        from apps.groups.models import GroupStudent
        from apps.groups.serializers import GroupListSerializer
        
        active_groups = GroupStudent.objects.filter(
            student=obj,
            is_active=True
        ).select_related('group')
        
        groups = [gs.group for gs in active_groups]
        return GroupListSerializer(groups, many=True).data
    
    def get_total_debt(self, obj):
        from apps.payments.models import DebtSnapshot
        
        try:
            latest_debt = DebtSnapshot.objects.filter(student=obj).latest('snapshot_date')
            return float(latest_debt.total_debt)
        except DebtSnapshot.DoesNotExist:
            return 0.0


class StudentListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for student lists
    """
    full_name = serializers.CharField(source='get_full_name', read_only=True)
    phone_masked = serializers.SerializerMethodField()
    parent_phone = serializers.CharField(source='student_profile.parent_phone', read_only=True)
    current_groups_count = serializers.SerializerMethodField()
    total_debt = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'full_name', 'email', 'phone_masked',
            'parent_phone', 'is_active', 'current_groups_count',
            'total_debt', 'date_joined'
        ]
    
    def get_phone_masked(self, obj):
        from apps.core.utils import mask_phone_number
        return mask_phone_number(obj.phone)
    
    def get_current_groups_count(self, obj):
        from apps.groups.models import GroupStudent
        return GroupStudent.objects.filter(student=obj, is_active=True).count()
    
    def get_total_debt(self, obj):
        from apps.payments.models import DebtSnapshot
        
        try:
            latest_debt = DebtSnapshot.objects.filter(student=obj).latest('snapshot_date')
            return float(latest_debt.total_debt)
        except DebtSnapshot.DoesNotExist:
            return 0.0


class StudentCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating students
    """
    student_profile = StudentProfileSerializer(required=False)
    password = serializers.CharField(write_only=True, required=False)
    
    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'phone', 'password', 'is_active', 'student_profile'
        ]
    
    def create(self, validated_data):
        student_profile_data = validated_data.pop('student_profile', {})
        password = validated_data.pop('password', None)
        
        # Set role to student
        validated_data['role'] = User.STUDENT
        
        user = User.objects.create_user(**validated_data)
        if password:
            user.set_password(password)
            user.save()
        
        # Update student profile if provided
        if student_profile_data and hasattr(user, 'student_profile'):
            profile_serializer = StudentProfileSerializer(
                user.student_profile,
                data=student_profile_data,
                partial=True,
                context=self.context
            )
            if profile_serializer.is_valid():
                profile_serializer.save()
        
        return user
    
    def update(self, instance, validated_data):
        student_profile_data = validated_data.pop('student_profile', None)
        password = validated_data.pop('password', None)
        
        # Update user fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        
        # Update student profile if provided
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
    