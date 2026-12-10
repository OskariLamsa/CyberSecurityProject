import datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Choice, Question, Vote


class PollVotingTests(TestCase):
    def setUp(self):
        now = timezone.now()
        self.question = Question.objects.create(
            question_text='Which option?',
            starts_at=now - datetime.timedelta(hours=1),
            ends_at=now + datetime.timedelta(hours=1),
        )
        self.choice = Choice.objects.create(question=self.question, choice_text='Option A')
        self.other_choice = Choice.objects.create(question=self.question, choice_text='Option B')
        self.user = get_user_model().objects.create_user(username='employee', password='secret')
        self.vote_url = reverse('polls:vote', args=(self.question.pk,))

    def test_vote_requires_login(self):
        response = self.client.post(self.vote_url, {'choice': self.choice.pk})

        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('polls:login'), response.url)
        self.assertEqual(Vote.objects.count(), 0)

    def test_question_list_displays_available_questions(self):
        response = self.client.get(reverse('polls:index'))

        self.assertContains(response, self.question.question_text)
        self.assertContains(response, '(Open)')

    def test_authenticated_user_vote_is_recorded_once(self):
        self.client.force_login(self.user)

        first_response = self.client.post(self.vote_url, {'choice': self.choice.pk})
        second_response = self.client.post(self.vote_url, {'choice': self.other_choice.pk})

        self.assertRedirects(
            first_response,
            reverse('polls:results', args=(self.question.pk,)),
        )
        self.assertRedirects(
            second_response,
            reverse('polls:results', args=(self.question.pk,)),
        )
        self.assertEqual(Vote.objects.filter(user=self.user, question=self.question).count(), 1)
        self.choice.refresh_from_db()
        self.other_choice.refresh_from_db()
        self.assertEqual(self.choice.votes, 1)
        self.assertEqual(self.other_choice.votes, 0)

    def test_vote_is_rejected_after_question_closes(self):
        self.question.ends_at = timezone.now() - datetime.timedelta(seconds=1)
        self.question.save()
        self.client.force_login(self.user)

        response = self.client.post(self.vote_url, {'choice': self.choice.pk})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Vote.objects.count(), 0)
        self.choice.refresh_from_db()
        self.assertEqual(self.choice.votes, 0)

    @patch.object(Question, 'is_active', side_effect=(True, False))
    def test_vote_is_rejected_if_question_closes_during_submission(self, is_active):
        self.client.force_login(self.user)

        response = self.client.post(self.vote_url, {'choice': self.choice.pk})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Vote.objects.count(), 0)
        self.choice.refresh_from_db()
        self.assertEqual(self.choice.votes, 0)

    def test_choice_from_another_question_is_rejected(self):
        other_question = Question.objects.create(
            question_text='Different question?',
            starts_at=timezone.now() - datetime.timedelta(hours=1),
            ends_at=timezone.now() + datetime.timedelta(hours=1),
        )
        unrelated_choice = Choice.objects.create(question=other_question, choice_text='Other')
        self.client.force_login(self.user)

        response = self.client.post(self.vote_url, {'choice': unrelated_choice.pk})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Vote.objects.count(), 0)

    def test_question_admin_is_staff_only(self):
        add_url = reverse('admin:polls_question_add')
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(add_url).status_code, 302)

        admin_user = get_user_model().objects.create_superuser(
            username='admin', email='admin@example.com', password='secret'
        )
        self.client.force_login(admin_user)
        self.assertEqual(self.client.get(add_url).status_code, 200)


class QuestionAvailabilityTests(TestCase):
    def test_question_is_active_only_within_its_time_window(self):
        now = timezone.now()
        question = Question(
            question_text='Time-limited question',
            starts_at=now,
            ends_at=now + datetime.timedelta(minutes=1),
        )

        self.assertTrue(question.is_active())

        question.starts_at = now + datetime.timedelta(seconds=1)
        self.assertFalse(question.is_active())
        question.starts_at = now - datetime.timedelta(minutes=2)
        question.ends_at = now
        self.assertFalse(question.is_active())
