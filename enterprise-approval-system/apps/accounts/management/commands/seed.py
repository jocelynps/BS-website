"""`python manage.py seed [--demo]` — idempotent seed data.

Core seed (always): the three departments and the five roles.
Demo seed (`--demo`): development-only demo accounts. Refused unless DEBUG is on or
ALLOW_DEMO_SEED=true is set explicitly. Passwords are never stored in the repository:
set DEMO_ACCOUNT_PASSWORD in your local .env, or a random one is generated and printed once.
"""
import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.services import seeding


class Command(BaseCommand):
    help = "Seed departments and roles (idempotent). Use --demo for development demo accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--demo",
            action="store_true",
            help="Also create development-only demo accounts (never for real deployments).",
        )

    def handle(self, *args, **options):
        dept = seeding.seed_departments()
        roles = seeding.seed_roles()
        self.stdout.write(
            f"Departments: {len(dept.created)} created, {len(dept.existing)} already present."
        )
        self.stdout.write(
            f"Roles: {len(roles.created)} created, {len(roles.existing)} already present."
        )

        if not options["demo"]:
            return

        allowed = settings.DEBUG or os.environ.get("ALLOW_DEMO_SEED", "").lower() in ("1", "true", "yes")
        if not allowed:
            raise CommandError(
                "Refusing to create demo accounts: DEBUG is off. Set ALLOW_DEMO_SEED=true "
                "only for a local/demo environment."
            )

        password = os.environ.get("DEMO_ACCOUNT_PASSWORD", "").strip()
        generated = False
        if not password:
            password = seeding.generate_demo_password()
            generated = True

        try:
            report = seeding.seed_demo_users(password)
        except Exception as exc:  # e.g. password rejected by validators
            raise CommandError(f"Could not create demo accounts: {exc}") from exc

        self.stdout.write(
            f"Demo accounts: {len(report.created)} created, {len(report.existing)} already present "
            "(existing accounts and passwords were not touched)."
        )
        if report.created:
            self.stdout.write("Created: " + ", ".join(report.created))
            if generated:
                self.stdout.write(
                    self.style.WARNING(
                        f"Generated demo password (shown only once): {password}\n"
                        "Set DEMO_ACCOUNT_PASSWORD in your local .env to choose your own."
                    )
                )
            else:
                self.stdout.write("Demo password taken from DEMO_ACCOUNT_PASSWORD.")
