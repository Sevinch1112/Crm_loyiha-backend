from django.db import models
from django.contrib.auth import get_user_model
from apps.core.models import AuditableModel

User = get_user_model()


class StudentDocument(AuditableModel):
    """
    Model for storing student documents
    """
    DOCUMENT_TYPES = [
        ('passport', 'Passport'),
        ('birth_certificate', 'Birth Certificate'),
        ('photo', 'Photo'),
        ('medical_certificate', 'Medical Certificate'),
        ('other', 'Other'),
    ]
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='documents',
        limit_choices_to={'role': User.STUDENT}
    )
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPES)
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='students/documents/')
    description = models.TextField(blank=True)
    
    class Meta:
        db_table = 'students_document'
        verbose_name = 'Student Document'
        verbose_name_plural = 'Student Documents'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.title}"


class StudentNote(AuditableModel):
    """
    Model for storing notes about students
    """
    NOTE_TYPES = [
        ('general', 'General'),
        ('academic', 'Academic'),
        ('behavioral', 'Behavioral'),
        ('medical', 'Medical'),
        ('parent_contact', 'Parent Contact'),
    ]
    
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notes',
        limit_choices_to={'role': User.STUDENT}
    )
    note_type = models.CharField(max_length=20, choices=NOTE_TYPES, default='general')
    title = models.CharField(max_length=200)
    content = models.TextField()
    is_important = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'students_note'
        verbose_name = 'Student Note'
        verbose_name_plural = 'Student Notes'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.title}"


class StudentProgress(AuditableModel):
    """
    Model for tracking student progress in groups
    """
    student = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='progress_records',
        limit_choices_to={'role': User.STUDENT}
    )
    group = models.ForeignKey(
        'groups.Group',
        on_delete=models.CASCADE,
        related_name='progress_records'
    )
    month = models.DateField(help_text="First day of the month")
    attendance_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Attendance percentage for the month"
    )
    average_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Average exam score for the month"
    )
    teacher_comment = models.TextField(blank=True)
    
    class Meta:
        db_table = 'students_progress'
        verbose_name = 'Student Progress'
        verbose_name_plural = 'Student Progress Records'
        unique_together = ['student', 'group', 'month']
        ordering = ['-month']
    
    def __str__(self):
        return f"{self.student.get_full_name()} - {self.group.name} ({self.month.strftime('%Y-%m')})"
