import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


def default_end_time():
    return timezone.now() + datetime.timedelta(days=7)

class UserProfile(models.Model):
    user  = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    has_changed_password = models.BooleanField(default=False)
    security_question_answer = models.CharField(max_length=200, blank=True, default='')

    def __str__(self):
        return self.user.username


class Question(models.Model):
    question_text = models.CharField(max_length=200)
    starts_at = models.DateTimeField('starts at', default=timezone.now)
    ends_at = models.DateTimeField('ends at', default=default_end_time)

    def is_active(self):
        now = timezone.now()
        return self.starts_at <= now < self.ends_at

    def clean(self):
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({'ends_at': 'The end time must be after the start time.'})

    def __str__(self):
        return self.question_text


class Choice(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='choices')
    choice_text = models.CharField(max_length=200)

    def __str__(self):
        return self.choice_text

# UNSAFE, Cryptographic Failure
"""
class Vote(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    choice = models.ForeignKey(
        Choice,
        on_delete=models.CASCADE,
        related_name='votes'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'question'],
                name='unique_user_vote_per_question'
            )
        ]

    def clean(self):
        if (
            self.choice_id
            and self.question_id
            and self.choice.question_id != self.question_id
        ):
            raise ValidationError({
                'choice': 'The selected choice must belong to this question.'
            })

# /END UNSAFE, Cryptographic Failure
"""
## SAFE, Cryptographic Fix/

class Vote(models.Model):
    encrypted_user_id = models.TextField()
    voter_fingerprint = models.CharField(max_length=64)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    choice = models.ForeignKey(
        Choice,
        on_delete=models.CASCADE,
        related_name='votes'
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['voter_fingerprint', 'question'],
                name='unique_user_vote_per_question'
            )
        ]

    def clean(self):
        if (
            self.choice_id
            and self.question_id
            and self.choice.question_id != self.question_id
        ):
            raise ValidationError({
                'choice': 'The selected choice must belong to this question.'
            })

## /END SAFE, Cryptographic Fix

# Used by safe mode as a mechanism to reset a password
class PasswordResetRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='password_reset_requests'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )

    def __str__(self):
        return f"Password reset request: {self.user.username} ({self.status})"

# Logging for the app. Mostly admin actions
class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('login', 'Admin login'),
        ('logout', 'Admin logout'),
        ('create', 'Created object'),
        ('update', 'Modified object'),
        ('delete', 'Deleted object'),
        ('password_reset', 'Password reset'),
        ('failed_login', 'Failed login'),
    ]

    administrator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    action = models.CharField(
        max_length=30,
        choices=ACTION_CHOICES
    )

    target = models.CharField(max_length=200)

    timestamp = models.DateTimeField(auto_now_add=True)

    details = models.TextField(blank=True)

    def __str__(self):
        return f"{self.action}: {self.target}"

