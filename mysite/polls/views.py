from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from .models import Choice, Question, Vote, UserProfile


def index(request):
    latest_question_list = Question.objects.order_by('-starts_at')[:20]
    if request.user.is_authenticated:
        has_changed_password = request.user.profile.has_changed_password
    else:
        has_changed_password = False
    return render(request, 'polls/index.html', {'latest_question_list': latest_question_list, 'has_changed_password': has_changed_password})


def detail(request, question_id):
    question = get_object_or_404(Question, pk=question_id)
    has_voted = request.user.is_authenticated and Vote.objects.filter(
        user=request.user, question=question
    ).exists()
    return render(request, 'polls/detail.html', {
        'question': question,
        'has_voted': has_voted,
    })


def results(request, question_id):
    question = get_object_or_404(Question, pk=question_id)
    return render(request, 'polls/results.html', {'question': question})

@login_required
def submit_password(request):
    # Only allow POST
    if request.method != 'POST':
        return HttpResponseRedirect(reverse('polls:index'))

    # Validate old password
    old_password = request.POST.get('old_password')
    if not request.user.check_password(old_password):
        return render(request, 'polls/change_password.html', {
            'error_message': 'Incorrect old password.',
        }, status=400)

    # See if password fields are filled
    new_password = request.POST.get('new_password')
    new_password_confirm = request.POST.get('new_password_confirm')
    if not new_password or not new_password_confirm:
        return render(request, 'polls/change_password.html', {
            'error_message': 'Please fill all password fields.',
        }, status=400)

    # See if new passwords match
    if new_password != new_password_confirm:
        return render(request, 'polls/change_password.html', {
            'error_message': 'The new passwords do not match.',
        }, status=400)

    # See if user is trying to use the old password as the new one
    if new_password == old_password:
        return render(request, 'polls/change_password.html', {
            'error_message': 'The new password must be different from the old password.',
        }, status=400)
    
    request.user.set_password(new_password)
    request.user.save()
    # Update the UserProfile to indicate that the user has changed their password
    profile, created = UserProfile.objects.get_or_create(user=request.user)
    profile.has_changed_password = True
    profile.save()
    return render(request, 'polls/redirect.html', {
        'message': 'Your password has been changed successfully.'
    })

@login_required
def change_password(request):
    return render(request, 'polls/change_password.html')

@login_required
def vote(request, question_id):
    if request.method != 'POST':
        return HttpResponseRedirect(reverse('polls:detail', args=(question_id,)))

    # User must have changed their password before voting
    question = get_object_or_404(Question, pk=question_id)
    if request.user.profile.has_changed_password is False:
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': 'You must change your password before voting!',
        }, status=403)
    # Can't vote on expired questions
    if not question.is_active():
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': 'This question is not currently accepting votes.',
        }, status=400)

    try:
        selected_choice = question.choices.get(pk=request.POST['choice'])
    except (KeyError, Choice.DoesNotExist, ValueError):
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': 'Please select one of the available choices.',
        }, status=400)

    if Vote.objects.filter(user=request.user, question=question).exists():
        return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))

    try:
        with transaction.atomic():
            if not question.is_active():
                return render(request, 'polls/detail.html', {
                    'question': question,
                    'error_message': 'This question is not currently accepting votes.',
                }, status=400)
            Vote.objects.create(user=request.user, question=question, choice=selected_choice)
            Choice.objects.filter(pk=selected_choice.pk).update(votes=F('votes') + 1)
    except IntegrityError:
        return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))

    return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))
