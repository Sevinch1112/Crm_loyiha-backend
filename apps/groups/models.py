from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.core.models import AuditableModel
from apps.courses.models import Course
from apps.rooms.models import Room
from django.contrib.auth import get_user_model

User = get_user_model()


class Group(AuditableModel):
    """
    Group model for managing student groups
    """
    STATUS_CHOICES = [
        ('planning', 'Planning'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('archived', 'Archived'),
        ('cancelled', 'Cancelled'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='groups'
    )
    teacher = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='teaching_groups',
        limit_choices_to={'role': User.TEACHER}
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='groups'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='planning'
    )
    planned_start = models.DateField()
    planned_end = models.DateField()
    actual_start = models.DateField(null=True, blank=True)
    actual_end = models.DateField(null=True, blank=True)
    max_students = models.PositiveIntegerField(default=15)
    
    class Meta:
        db_table = 'groups_group'
        verbose_name = 'Group'
        verbose_name_plural = 'Groups'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.name} - {self.course.title}"
    
    def clean(self):
        """
        Validate group constraints
        """
        if self.planned_start >= self.planned_end:
            raise ValidationError("Planned start date must be before planned end date")
        
        if self.actual_start and self.actual_end:
            if self.actual_start >= self.actual_end:
                raise ValidationError("Actual start date must be before actual end date")
        
        if self.teacher.role != User.TEACHER:
            raise ValidationError("Only teachers can be assigned to groups")
        
        if self.room and self.max_students > self.room.capacity:
            raise ValidationError(
                f"Max students ({self.max_students}) cannot exceed room capacity ({self.room.capacity})"
            )
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    @property
    def current_students_count(self):
        """Count of currently active students in the group"""
        return self.students.filter(is_active=True).count()
    
    @property
    def available_spots(self):
        """Number of available spots in the group"""
        return self.max_students - self.current_students_count
    
    @property
    def is_full(self):
        """Check if group is at capacity"""
        return self.current_students_count >= self.max_students
    
    @property
    def completion_percentage(self):
        """Calculate completion percentage based on dates"""
        if self.status != 'active' or not self.actual_start:
            return 0
        
        today = timezone.now().date()
        if today <= self.actual_start:
            return 0
        
        end_date = self.actual_end or self.planned_end
        if today >= end_date:
            return 100
        
        total_days = (end_date - self.actual_start).days
        elapsed_days = (today - self.actual_start).days
        
        return min(100, max(0, (elapsed_days / total_days) * 100))
    
    def activate(self):
        """Activate the group"""
        if self.status == 'planning':
            self.status = 'active'
            self.actual_start = timezone.now().date()
            self.save()
    
    def complete(self):
        """Complete the group"""
        if self.status == 'active':
            self.status = 'completed'
            self.actual_end = timezone.now().date()
            self.save()
    
    def archive(self):
        """Archive the group and deactivate all students"""
        self.status = 'archived'
        self.save()
        
        # Deactivate all group students
        GroupStudent.objects.filter(group=self, is_active=True).update(
            is_active=False,
            left_at=timezone.now()
        )


class GroupStudent(AuditableModel):
    """
    Many-to-many relationship between groups and students
    """
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='students'
    )
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='student_groups',
        limit_choices_to={'role': User.STUDENT}
    )
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'groups_student'
        verbose_name = 'Group Student'
        verbose_name_plural = 'Group Students'
        unique_together = ['group', 'student']
        ordering = ['joined_at']
    
    def __str__(self):
        return f"{self.student.get_full_name()} in {self.group.name}"
    
    def clean(self):
        """
        Validate group student constraints
        """
        if self.student.role != User.STUDENT:
            raise ValidationError("Only students can be added to groups")
        
        if self.is_active and self.group.is_full:
            # Check if this is an existing student (update) or new student
            if not self.pk:  # New student
                raise ValidationError("Group is at maximum capacity")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def leave_group(self):
        """Remove student from group"""
        self.is_active = False
        self.left_at = timezone.now()
        self.save()
