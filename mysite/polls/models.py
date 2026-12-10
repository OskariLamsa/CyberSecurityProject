import datetime

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


def default_end_time():
    return timezone.now() + datetime.timedelta(days=7)

class UserProfile(models.Model):
    user  = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    has_changed_password = models.BooleanField(default=False)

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
    votes = models.IntegerField(default=0)

    def __str__(self):
        return self.choice_text


class Vote(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    choice = models.ForeignKey(Choice, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'question'],
                name='unique_user_vote_per_question'
            )
        ]

    def clean(self):
        if self.choice_id and self.question_id and self.choice.question_id != self.question_id:
            raise ValidationError({'choice': 'The selected choice must belong to this question.'})