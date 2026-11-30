"""Idempotent seed helpers.

Rules (all enforced by tests):
* Safe to run any number of times, e.g. on every container restart.
* Never modifies, resets or deletes an existing user, password, role assignment or
  department head.
* No password is hardcoded anywhere. Demo accounts get a password supplied through
  the environment, or a random one that is printed once.
"""
import secrets
from dataclasses import dataclass, field

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.db import transaction

from apps.accounts.constants import (
    DEFAULT_DEPARTMENTS,
    DEFAULT_ROLES,
    RoleCode,
    UserStatus,
)
from apps.accounts.models import Department, Role, UserRole
from apps.accounts.services.audit import log_admin_action

# (username, real name, role codes, department name or None, is department head, is_staff)
DEMO_ACCOUNTS = [
    ("demo_admin", "Demo Administrator", [RoleCode.ADMIN], "Finance", False, True),
    ("demo_employee", "Demo Employee", [RoleCode.EMPLOYEE], "R&D", False, False),
    ("demo_head_rd", "Demo R&D Head", [RoleCode.DEPT_HEAD], "R&D", True, False),
    ("demo_head_mkt", "Demo Marketing Head", [RoleCode.DEPT_HEAD], "Marketing", True, False),
    ("demo_finance", "Demo Finance Approver", [RoleCode.FINANCE], "Finance", False, False),
    ("demo_ceo", "Demo Enterprise Head", [RoleCode.ENTERPRISE_HEAD], None, False, False),
]


@dataclass
class SeedReport:
    created: list = field(default_factory=list)
    existing: list = field(default_factory=list)


def seed_departments():
    report = SeedReport()
    for name in DEFAULT_DEPARTMENTS:
        _, created = Department.objects.get_or_create(name=name)
        (report.created if created else report.existing).append(name)
    return report


def seed_roles():
    """Create missing roles only; names of existing roles are never overwritten."""
    report = SeedReport()
    for code, name in DEFAULT_ROLES:
        _, created = Role.objects.get_or_create(code=code, defaults={"name": name})
        (report.created if created else report.existing).append(code)
    return report


def generate_demo_password():
    return secrets.token_urlsafe(12)


@transaction.atomic
def seed_demo_users(password):
    """Create demo accounts that do not exist yet. Existing users are left completely untouched.

    Returns a SeedReport. Callers must run seed_departments() and seed_roles() first.
    """
    validate_password(password)  # same 8+ character rules as real users
    User = get_user_model()
    report = SeedReport()
    roles = {r.code: r for r in Role.objects.all()}
    departments = {d.name: d for d in Department.objects.all()}

    for username, real_name, role_codes, dept_name, is_head, is_staff in DEMO_ACCOUNTS:
        email = f"{username}@example.com"
        if User.objects.filter(username=username).exists() or User.objects.filter(email=email).exists():
            report.existing.append(username)
            continue

        department = departments.get(dept_name) if dept_name else None
        user = User(
            username=username,
            email=email,
            real_name=real_name,
            department=department,
            status=UserStatus.ACTIVE,
            is_staff=is_staff,
        )
        user.set_password(password)
        user.save()
        for code in role_codes:
            UserRole.objects.get_or_create(user=user, role=roles[code])
        # Only fill an empty head slot; never replace an existing head.
        if is_head and department is not None and department.head_user_id is None:
            department.head_user = user
            department.save(update_fields=["head_user"])
        log_admin_action(None, "user", user.pk, "seed_demo_user", {"username": username})
        report.created.append(username)
    return report
