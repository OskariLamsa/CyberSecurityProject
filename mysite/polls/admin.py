from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.conf import settings
from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import PasswordResetRequest, UserProfile, AuditLog, Choice, Question, Vote

admin.site.unregister(Group)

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

    def save_model(self, request, obj, form, change):
            # Remember whether this is a new question.
            is_new_obj = not change
            super().save_model(request, obj, form, change)
    
            # Only record the event in safe mode.
            if settings.SECURITY_MODE == "safe":
                object_type = type(obj).__name__
                if is_new_obj:
                    print(f"Logged {object_type} creation")
                    AuditLog.objects.create(
                        administrator=request.user,
                        action="create",
                        target=f"{object_type}: {obj}",
                        details=f"Created a new {object_type} question."
                    )
                else:
                    print(f"Logged {object_type} edit")
                    AuditLog.objects.create(
                        administrator=request.user,
                        action="edit",
                        target=f"{object_type}: {obj}",
                        details=f"Edited {object_type}."
                    )
    
    def delete_model(self, request, obj):
        target = f"Question: {obj.question_text}"
        super().delete_model(request, obj)

        # Only record the event in safe mode.
        if settings.SECURITY_MODE == "safe":
            print("Logged question deletion")
            AuditLog.objects.create(
                administrator=request.user,
                action="delete",
                target=target,
                details="Deleted question."
            )

    def delete_queryset(self, request, queryset):
        deleted_questions = list(
            queryset.values_list('question_text', flat=True)
        )

        super().delete_queryset(request, queryset)

        if settings.SECURITY_MODE == "safe":
            print("Logged queryset deletion")

            AuditLog.objects.create(
                administrator=request.user,
                action="delete",
                target=f"Questions: {', '.join(deleted_questions)}",
                details=f"Deleted {len(deleted_questions)} questions."
            )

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

            if settings.SECURITY_MODE == "safe":
                print("Logged password reset approval")
                AuditLog.objects.create(
                    administrator=request.user,
                    action="password reset approval",
                    target=f"{user.username}",
                    details=f"password reset for {user.username}"
                )

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):

    list_display = (
        'timestamp',
        'administrator',
        'action',
        'target',
        'details',
    )

    list_filter = (
        'action',
        'timestamp',
    )

    search_fields = (
        'target',
        'details',
        'administrator__username',
    )

    ordering = ('-timestamp',)

    readonly_fields = (
        'administrator',
        'action',
        'target',
        'timestamp',
        'details',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

User = get_user_model()

# Replacing django's admin with a custom one
admin.site.unregister(User)


@admin.register(User)
class AuditedUserAdmin(UserAdmin):

# The idea of this custom admin class is that we are appending logging
# into all relevant actions. We use super() to do the action as normal
# and then save the log into the database if we are in safe mode.
# Every time we log, there should also be a print visible in console.

    def save_model(self, request, obj, form, change):
        # Remember whether this is a new user.
        is_new_obj = not change
        super().save_model(request, obj, form, change)

        # Only record the event in safe mode.
        if settings.SECURITY_MODE == "safe":
            object_type = type(obj).__name__
            if is_new_obj:
                print(f"Logged {object_type} creation")
                AuditLog.objects.create(
                    administrator=request.user,
                    action="create",
                    target=f"{object_type}: {obj}",
                    details=f"Created a new {object_type} account."
                )
            else:
                print(f"Logged {object_type} edit")
                AuditLog.objects.create(
                    administrator=request.user,
                    action="edit",
                    target=f"{object_type}: {obj}",
                    details=f"Edited {object_type}."
                )

    def delete_model(self, request, obj):
        target = f"User: {obj.username}"
        super().delete_model(request, obj)

        # Only record the event in safe mode.
        if settings.SECURITY_MODE == "safe":
            print("Logged user deletion")
            AuditLog.objects.create(
                administrator=request.user,
                action="delete",
                target=target,
                details="Deleted user account."
            )

    def delete_queryset(self, request, queryset):
        deleted_users = list(
            queryset.values_list('username', flat=True)
        )

        super().delete_queryset(request, queryset)

        if settings.SECURITY_MODE == "safe":
            print("Logged queryset deletion")

            AuditLog.objects.create(
                administrator=request.user,
                action="delete",
                target=f"Users: {', '.join(deleted_users)}",
                details=f"Deleted {len(deleted_users)} user accounts."
            )
