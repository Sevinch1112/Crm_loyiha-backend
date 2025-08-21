from rest_framework import serializers
from .models import Course
from apps.core.utils import format_currency


class CourseSerializer(serializers.ModelSerializer):
    """
    Serializer for Course model
    """
    total_price = serializers.ReadOnlyField()
    active_groups_count = serializers.ReadOnlyField()
    total_students_count = serializers.ReadOnlyField()
    price_monthly_formatted = serializers.SerializerMethodField()
    total_price_formatted = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    
    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'description', 'price_monthly',
            'price_monthly_formatted', 'duration_months', 'total_price',
            'total_price_formatted', 'is_active', 'active_groups_count',
            'total_students_count', 'created_at', 'updated_at',
            'created_by_name'
        ]
        read_only_fields = ['slug', 'created_at', 'updated_at']
    
    def get_price_monthly_formatted(self, obj):
        return format_currency(obj.price_monthly)
    
    def get_total_price_formatted(self, obj):
        return format_currency(obj.total_price)


class CourseCreateUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating courses
    """
    class Meta:
        model = Course
        fields = [
            'title', 'description', 'price_monthly',
            'duration_months', 'is_active'
        ]
    
    def validate_price_monthly(self, value):
        if value <= 0:
            raise serializers.ValidationError("Price must be greater than 0")
        return value
    
    def validate_duration_months(self, value):
        if value <= 0:
            raise serializers.ValidationError("Duration must be greater than 0")
        if value > 60:  # Max 5 years
            raise serializers.ValidationError("Duration cannot exceed 60 months")
        return value


class CourseListSerializer(serializers.ModelSerializer):
    """
    Simplified serializer for course lists
    """
    price_monthly_formatted = serializers.SerializerMethodField()
    active_groups_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'price_monthly',
            'price_monthly_formatted', 'duration_months',
            'active_groups_count', 'is_active'
        ]
    
    def get_price_monthly_formatted(self, obj):
        return format_currency(obj.price_monthly)
        