from django.db import models
from django.core.exceptions import ValidationError
from apps.core.models import AuditableModel
from apps.groups.models import Group
from apps.rooms.models import Room


class Lesson(AuditableModel):
    """
    Regular lesson schedule for groups
    """
    WEEKDAY_CHOICES = [
        (0, 'Monday'),
        (1, 'Tuesday'),
        (2, 'Wednesday'),
        (3, 'Thursday'),
        (4, 'Friday'),
        (5, 'Saturday'),
        (6, 'Sunday'),
    ]
    
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='lessons'
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.CASCADE,
        related_name='lessons'
    )
    weekday = models.IntegerField(choices=WEEKDAY_CHOICES)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'schedules_lesson'
        verbose_name = 'Lesson'
        verbose_name_plural = 'Lessons'
        unique_together = ['group', 'weekday', 'start_time']
        ordering = ['weekday', 'start_time']
    
    def __str__(self):
        return f"{self.group.name} - {self.get_weekday_display()} {self.start_time}-{self.end_time}"
    
    def clean(self):
        """
        Validate lesson constraints
        """
        if self.start_time >= self.end_time:
            raise ValidationError("Start time must be before end time")
        
        # Check for room conflicts on the same weekday and time
        conflicting_lessons = Lesson.objects.filter(
            room=self.room,
            weekday=self.weekday,
            is_active=True
        ).exclude(pk=self.pk)
        
        for lesson in conflicting_lessons:
            if (self.start_time < lesson.end_time and self.end_time > lesson.start_time):
                raise ValidationError(
                    f"Room {self.room.name} is already booked on {self.get_weekday_display()} "
                    f"from {lesson.start_time} to {lesson.end_time}"
                )
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    @property
    def duration_hours(self):
        """Calculate lesson duration in hours"""
        from datetime import datetime, timedelta
        start = datetime.combine(datetime.today(), self.start_time)
        end = datetime.combine(datetime.today(), self.end_time)
        duration = end - start
        return duration.total_seconds() / 3600


class CalendarOverride(AuditableModel):
    """
    Calendar overrides for specific dates (cancellations, rescheduling)
    """
    date = models.DateField()
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        related_name='calendar_overrides'
    )
    room = models.ForeignKey(
        Room,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='calendar_overrides'
    )
    is_canceled = models.BooleanField(default=False)
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    note = models.TextField(blank=True)
    
    class Meta:
        db_table = 'schedules_calendar_override'
        verbose_name = 'Calendar Override'
        verbose_name_plural = 'Calendar Overrides'
        unique_together = ['date', 'group']
        ordering = ['date']
    
    def __str__(self):
        status = "Canceled" if self.is_canceled else "Rescheduled"
        return f"{self.group.name} - {self.date} ({status})"
    
    def clean(self):
        """
        Validate calendar override constraints
        """
        if not self.is_canceled:
            if not self.start_time or not self.end_time:
                raise ValidationError("Start time and end time are required for rescheduled lessons")
            
            if self.start_time >= self.end_time:
                raise ValidationError("Start time must be before end time")
            
            if not self.room:
                raise ValidationError("Room is required for rescheduled lessons")
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    @property
    def duration_hours(self):
        """Calculate override duration in hours"""
        if self.is_canceled or not self.start_time or not self.end_time:
            return 0
        
        from datetime import datetime
        start = datetime.combine(self.date, self.start_time)
        end = datetime.combine(self.date, self.end_time)
        duration = end - start
        return duration.total_seconds() / 3600
