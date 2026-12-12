from django.contrib import admin
from django.contrib.auth.password_validation import validate_password
from .models import Choice, Question, Vote
from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import PasswordResetRequest, UserProfile

class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2
    min_num = 2
    validate_min = True


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ('question_text', 'starts_at', 'ends_at')
    list_filter = ('starts_at', 'ends_at')
    inlines = [ChoiceInline]

#used in the safe version of the app
class PasswordResetRequestAdminForm(forms.ModelForm):
    temporary_password = forms.CharField(
        label="Temporary password",
        widget=forms.PasswordInput,
        required=False,
        help_text="Enter a temporary password when approving the request."
    )

    confirm_temporary_password = forms.CharField(
        label="Confirm temporary password",
        widget=forms.PasswordInput,
        required=False
    )

    class Meta:
        model = PasswordResetRequest
        fields = ['user', 'status']

    def clean(self):
        cleaned_data = super().clean()

        status = cleaned_data.get('status')
        password = cleaned_data.get('temporary_password')
        confirmation = cleaned_data.get('confirm_temporary_password')

        # Only require a password when completing a pending request.
        if self.instance.status == 'pending' and status == 'completed':
            if not password:
                self.add_error('temporary_password', 'Enter a temporary password.')

            if password != confirmation:
                self.add_error(
                    'confirm_temporary_password',
                    'The passwords do not match.'
                )

            if password:
                try:
                    validate_password(password, user=self.instance.user)
                except ValidationError as error:
                    self.add_error('temporary_password', error)

        return cleaned_data

@admin.register(PasswordResetRequest)
class PasswordResetRequestAdmin(admin.ModelAdmin):
    form = PasswordResetRequestAdminForm

    list_display = ('user', 'created_at', 'status')
    list_filter = ('status',)
    ordering = ('created_at',)

    readonly_fields = ('user', 'created_at')

    fields = (
        'user',
        'created_at',
        'status',
        'temporary_password',
        'confirm_temporary_password',
    )

    @transaction.atomic
    def save_model(self, request, obj, form, change):
        was_pending = (
            change
            and PasswordResetRequest.objects.filter(
                pk=obj.pk,
                status='pending'
            ).exists()
        )

        super().save_model(request, obj, form, change)

        # Only reset the password when a pending request is completed.
        if was_pending and obj.status == 'completed':
            temporary_password = form.cleaned_data['temporary_password']

            user = obj.user
            user.set_password(temporary_password)
            user.save(update_fields=['password'])

            profile, created = UserProfile.objects.get_or_create(
                user=user
            )
            profile.has_changed_password = False
            profile.save()