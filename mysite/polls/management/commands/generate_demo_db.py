
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections


from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction

from polls.models import Question, Choice, Vote


class Command(BaseCommand):
    help = "Generate a fresh demonstration database"

    def add_arguments(self, parser):
        parser.add_argument(
            "--security-version",
            choices=["safe", "unsafe"],
            required=True,
        )

    def handle(self, *args, **options):
        version = options["security_version"]

        # Verify that the selected settings match the requested version.
        configured_mode = getattr(settings, "SECURITY_MODE", None)

        if configured_mode != version:
            raise CommandError(
                f"Requested '{version}', but settings use "
                f"'{configured_mode}'."
            )

        expected_path = (
            Path(settings.BASE_DIR) / f"db_{version}.sqlite3"
        )
        configured_path = Path(settings.DATABASES["default"]["NAME"])

        if configured_path.resolve() != expected_path.resolve():
            raise CommandError("Unexpected database path.")

        if settings.DATABASES["default"]["ENGINE"] != (
            "django.db.backends.sqlite3"
        ):
            raise CommandError("This command is designed for SQLite.")

        self.stdout.write(f"Generating {version} database...")

        connections.close_all()

        # Delete the old database.
        for path in (
            expected_path,
            Path(str(expected_path) + "-wal"),
            Path(str(expected_path) + "-shm"),
        ):
            if path.exists():
                path.unlink()

        # Create the database tables.
        call_command("migrate", interactive=False)

        # Populate the database.
        alice, bob, charlie = self.populate_database(version)

        self.stdout.write(
            self.style.SUCCESS(
                f"Successfully created and populated {version} database."
            )
        )
        # Populate the database with questions and votes

        self.question_and_vote_populator("Do you feel overworked?", version, alice, bob, charlie)
        self.question_and_vote_populator("Do you feel supported by your manager?", version, alice, bob, charlie)
        self.question_and_vote_populator("Are you satisfied with your work-life balance?", version, alice, bob, charlie)

    @transaction.atomic
    def populate_database(self, version):
        User = get_user_model()

        demo_password = "password123"

        # Create employees.
        alice = User.objects.create_user(
            username="alice",
            password=demo_password,
        )

        bob = User.objects.create_user(
            username="bob",
            password=demo_password,
        )

        charlie = User.objects.create_user(
            username="charlie",
            password=demo_password,
        )

        # Create an administrator.
        User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password=demo_password,
        )
        return alice, bob, charlie

    def question_and_vote_populator(self,question_text, version, user1, user2, user3):
        # Create a question that is currently active.
        from django.utils import timezone
        import datetime

        now = timezone.now()
        question = Question.objects.create(
            question_text=question_text,
            starts_at=now - datetime.timedelta(hours=1),
            ends_at=now + datetime.timedelta(days=7),
        )

        # Create the answer choices.
        yes = Choice.objects.create(
            question=question,
            choice_text="Yes",
        )

        no = Choice.objects.create(
            question=question,
            choice_text="No",
        )

        sometimes = Choice.objects.create(
            question=question,
            choice_text="Sometimes",
        )

        # The same voting pattern is used in both versions.
        votes = [
            (user1, yes),
            (user2, no),
            (user3  , yes),
        ]

        if version == "unsafe":
            # UNSAFE: direct relationship between user and vote.
            for user, choice in votes:
                Vote.objects.create(
                    user=user,
                    question=question,
                    choice=choice,
                )

        else:
            # SAFE: encrypted user ID and keyed fingerprint.
            from polls.crypto import (
                encrypt_user_id,
                generate_voter_fingerprint,
            )

            for user, choice in votes:
                Vote.objects.create(
                    encrypted_user_id=encrypt_user_id(user.pk),
                    voter_fingerprint=generate_voter_fingerprint(
                        user.pk,
                        question.pk,
                    ),
                    question=question,
                    choice=choice,
    )

