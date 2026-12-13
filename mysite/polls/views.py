from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash, get_user_model
from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render, redirect
from django.urls import reverse
from django.conf import settings
from polls.crypto import generate_voter_fingerprint, encrypt_user_id

from .models import Choice, Question, Vote, UserProfile, PasswordResetRequest, AuditLog


def index(request):
    search_query = request.GET.get('q', '')

    if search_query:
        if settings.SECURITY_MODE == "unsafe":
            # UNSAFE: user input is inserted directly into SQL.
            sql = (
                "SELECT * FROM polls_question "
                f"WHERE question_text LIKE '%{search_query}%' "
                "ORDER BY starts_at DESC LIMIT 20"
            )
            latest_question_list = Question.objects.raw(sql)

        else:
            # SAFE: Let Django handle the query safely.
            latest_question_list = (
                Question.objects
                .filter(question_text__icontains=search_query)
                .order_by('-starts_at')[:20]
            )
    else:
        latest_question_list = Question.objects.order_by('-starts_at')[:20]

    if request.user.is_authenticated:
        has_changed_password = request.user.profile.has_changed_password
    else:
        has_changed_password = False

    needs_to_answer_security_question = False
    try:
        security_question_answer = request.user.profile.security_question_answer
        if security_question_answer == '' and settings.SECURITY_MODE == "unsafe":
            needs_to_answer_security_question = True
    except:
        needs_to_answer_security_question = False

    return render(request, 'polls/index.html', {
        'latest_question_list': latest_question_list,
        'has_changed_password': has_changed_password,
        'search_query': search_query,
        'needs_to_answer_security_question': needs_to_answer_security_question,
    })

def security_question(request):
    return render(request, 'polls/security_question.html')

@login_required
def submit_security_question(request):
    if request.method != "POST":
        return render(request, 'polls/security_question.html')

    user=request.user
    answer = request.POST.get('answer', '').strip()

    if not answer:
        return render(request, 'polls/security_question.html',{
            'error': 'Please enter an answer.'
        })

    user.profile.security_question_answer = answer
    user.profile.save()


    return render(request, 'polls/redirect.html', {
    'message': 'You have answered the security question successfully!'
    })

def detail(request, question_id):
    question = get_object_or_404(Question, pk=question_id)

    has_voted = False

    if request.user.is_authenticated:
        if settings.SECURITY_MODE == "unsafe":
            # UNSAFE: identify the voter using the direct user relationship.
            has_voted = Vote.objects.filter(
                user=request.user,
                question=question
            ).exists()

        else:
            # SAFE: identify the voter using a keyed fingerprint.
            from polls.crypto import generate_voter_fingerprint

            fingerprint = generate_voter_fingerprint(
                request.user.pk,
                question.pk
            )

            has_voted = Vote.objects.filter(
                voter_fingerprint=fingerprint,
                question=question
            ).exists()

    return render(request, 'polls/detail.html', {
        'question': question,
        'has_voted': has_voted,
    })

def recover_password_submit(request):
    if request.method != "POST":
        return render(request, 'polls/index.html')

    User = get_user_model()
    username = request.POST.get('username', '')
    try:
        user = User.objects.get(username=username)
    except:
        return render(request, 'polls/recover_password.html', {
                        'security_mode': 'unsafe',
                        'error': 'This user does not exist in our company'
                    }, status=400)
    
    user_answer = user.profile.security_question_answer
    answer = request.POST.get('answer', '')

    if answer.lower() != user_answer.lower():
        return render(request, 'polls/recover_password.html', {
                'security_mode': 'unsafe',
                'error': 'You did not answer the security question correctly!'
            }, status=400)

    new_password = request.POST.get('new_password', '')
    confirm_password = request.POST.get('confirm_password', '')

    if new_password != confirm_password:
        return render(request, 'polls/recover_password.html', {
                'security_mode': 'unsafe',
                'error': 'The passwords did not match!'
            }, status= 400)

    user.set_password(new_password)
    user.save()

    return render(request, 'polls/redirect.html', {
        'message': 'You have changed your password successfully!'
        })

def recover_password(request):
    if settings.SECURITY_MODE == "unsafe":
        return render(request, 'polls/recover_password.html', {'security_mode': "unsafe"})
    else:
        return render(request, 'polls/recover_password.html', {'security_mode': "safe"})
    
def request_password_reset(request):
    if request.method != 'POST':
        return redirect('polls:recover_password')
    
    username = request.POST.get('username', '').strip()

    try:
        User = get_user_model()
        user = User.objects.get(username=username)
    except User.DoesNotExist:
        # Show the same response whether the account exists or not.
        return render(request, 'polls/recover_password.html', {
            'security_mode': settings.SECURITY_MODE,
            'message': 'If the account exists, a reset request has been submitted.',
        })

    PasswordResetRequest.objects.create(user=user)
    if settings.SECURITY_MODE == "safe":
        print("Logged password reset request")
        AuditLog.objects.create(
            administrator=None,
            action="password reset request",
            target=f"User: {username}",
            details=f"password reset for {username} requested"
        )


    return render(request, 'polls/recover_password.html', {
        'security_mode': settings.SECURITY_MODE,
        'message': 'If the account exists, a reset request has been submitted.',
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
    # SAFE, Broken Access Control Fix/
    user=request.user
    # /END SAFE, Broken Access Control Fix 
    """
    # UNSAFE, Broken Access Control/
    
    User = get_user_model()
    username = request.POST.get('username') # UNSAFE
    user = User.objects.get(username=username) #UNSAFE
    """
    # /END UNSAFE, Broken Access Control

    # User must have changed their password before voting
    if user.profile.has_changed_password is False:
        return render(request, 'polls/detail.html', {
            'question': question,
            'error_message': 'You must change your password before voting!',
        }, status=403)

    # This check is for security_answer, which is a feature only in unsafe mode
    if settings.SECURITY_MODE == "unsafe":
        answer = user.profile.security_question_answer
        if answer == '':
            return render(request, 'polls/detail.html', {
                        'question': question,
                        'error_message': 'You answer the security question before voting!',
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


            # UNSAFE, Cryptographic Failure/
            """
            existing_vote = Vote.objects.filter(user=user, question=question).first()
            # If the user has already voted, update their choice
            if existing_vote:
                print(f"User {user.username} has already voted on question {question.id}. Updating their choice.")
                existing_vote.choice = selected_choice
                existing_vote.save()
            else:
                print(f"User {user.username} has not voted on question {question.id}. Creating a new vote.")
                Vote.objects.create(user=user, question=question, choice=selected_choice)
            # /END UNSAFE, Cryptographic Failure
            """
            ## SAFE, Cryptographic Fix/
            fingerprint = generate_voter_fingerprint(user.id, question.id)
            encrypted_id = encrypt_user_id(user.id)
            Vote.objects.update_or_create(
                voter_fingerprint=fingerprint,
                question=question,
                defaults={'encrypted_user_id': encrypted_id, 'choice': selected_choice}
            )
            
            ## /END SAFE, Cryptographic Fix
    except IntegrityError:
        return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))
    print("returning successfully")
    return HttpResponseRedirect(reverse('polls:results', args=(question.id,)))
