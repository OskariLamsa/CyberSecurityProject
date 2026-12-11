from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse

from .models import Choice, Question, Vote, UserProfile, User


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

    if request.method == 'POST':
        form = PasswordChangeForm(
            user=request.user,
            data=request.POST
        )

        if form.is_valid():
            user = form.save()

            update_session_auth_hash(request, user)
            user.profile.has_changed_password = True
            user.profile.save()

            return render(request, 'polls/redirect.html', {
            'message': 'Your password has been changed successfully.'
    })

    else:
        form = PasswordChangeForm(user=request.user)

    return render(
        request,
        'polls/change_password.html',
        {'form': form}
    )

@login_required
def change_password(request):
    return render(request, 'polls/change_password.html')

@login_required
def vote(request, question_id):
    # Only allow POST 
    if request.method != 'POST':
        return HttpResponseRedirect(reverse('polls:detail', args=(question_id,)))

    question = get_object_or_404(Question, pk=question_id)
    user=request.user # SAFE
    print("begin request.POST print:")
    print(request.POST)
    #username = request.POST.get('username') # UNSAFE
    #user = User.objects.get(username=username) #UNSAFE

    # User must have changed their password before voting
    if user.profile.has_changed_password is False:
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

    # Validate that choice actually refers to the question
    try:
        selected_choice = question.choices.get(pk=request.POST['choice'])
    except (KeyError, Choice.DoesNotExist, ValueError):
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': 'Please select one of the available choices.',
        }, status=400)

    # At this point we have a valid vote. See if question is active
    try:
        if not question.is_active():
            return render(request, 'polls/detail.html', {
                'question': question,
                'error_message': 'This question is not currently accepting votes.',
                }, status=400)
        
        with transaction.atomic():
            existing_vote = Vote.objects.filter(user=user, question=question).first()
            
            # If the user has already voted, update their choice
            if existing_vote:
                print(f"User {user.username} has already voted on question {question.id}. Updating their choice.")
                existing_vote.choice = selected_choice
                existing_vote.save()
            else:
                print(f"User {user.username} has not voted on question {question.id}. Creating a new vote.")
                Vote.objects.create(user=user, question=question, choice=selected_choice)

    except IntegrityError:
        return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))
    print("returning successfully")
    return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))
