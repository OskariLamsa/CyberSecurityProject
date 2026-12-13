from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from django.conf import settings
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from .models import AuditLog, UserProfile


@receiver(user_logged_in)
def log_admin_login(sender, request, user, **kwargs):

    if not user.is_staff:
        return

    if settings.SECURITY_MODE == "safe":
        print("Logged admin login")

        AuditLog.objects.create(
            administrator=user,
            action="login",
            target=f"Admin: {user.username}",
            details="Administrator logged in."
        )


@receiver(user_logged_out)
def log_admin_logout(sender, request, user, **kwargs):

    if user is None or not user.is_staff:
        return

    if settings.SECURITY_MODE == "safe":
        print("Logged admin logout")

        AuditLog.objects.create(
            administrator=user,
            action="logout",
            target=f"Admin: {user.username}",
            details="Administrator logged out."
        )


@receiver(user_login_failed)
def log_failed_login(sender, credentials, request, **kwargs):

    if settings.SECURITY_MODE == "safe":
        username = credentials.get("username", "Unknown")

        print("Logged failed login")

        AuditLog.objects.create(
            administrator=None,
            action="failed_login",
            target=f"Username: {username}",
            details="Failed authentication attempt."
        )


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

