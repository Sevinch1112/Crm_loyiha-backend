from django.db import models
from django.utils.text import slugify
from apps.core.models import AuditableModel


class Course(AuditableModel):
    """
    Course model for educational programs
    """
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(blank=True)
    price_monthly = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        help_text="Monthly course fee in UZS"
    )
    duration_months = models.PositiveIntegerField(
        help_text="Course duration in months"
    )
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'courses_course'
        verbose_name = 'Course'
        verbose_name_plural = 'Courses'
        ordering = ['title']
    
    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)
    
    @property
    def total_price(self):
        """Calculate total course price"""
        return self.price_monthly * self.duration_months
    
    @property
    def active_groups_count(self):
        """Count of active groups for this course"""
        return self.groups.filter(status='active').count()
    
    @property
    def total_students_count(self):
        """Count of total students enrolled in this course"""
        from apps.groups.models import GroupStudent
        return GroupStudent.objects.filter(
            group__course=self,
            is_active=True
        ).count()
    