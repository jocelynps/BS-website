"""Accounts models: User, Department, Role, UserRole, AdminAuditLog.

Follows DesignDocument sections 4.1 and 4.4.
"""
from django.conf import settings
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models

from .constants import UserStatus


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    # Used later to resolve the "department head" approval step (DesignDocument 6.2).
    head_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="headed_departments",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Role(models.Model):
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class CustomUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        # A superuser created from the command line must be able to work immediately.
        extra_fields.setdefault("status", UserStatus.ACTIVE)
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    """Extends Django's user (DesignDocument 4.1).

    Registration can only ever create PENDING users (enforced in the registration
    service in a later stage). Roles and department are granted by an administrator.
    """

    # Django's first/last name are replaced by a single real_name.
    first_name = None
    last_name = None

    real_name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    department = models.ForeignKey(
        Department,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="members",
    )
    status = models.CharField(
        max_length=16,
        choices=UserStatus.CHOICES,
        default=UserStatus.PENDING,
        db_index=True,
    )
    roles = models.ManyToManyField(
        "Role",
        through="UserRole",
        related_name="users",
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    REQUIRED_FIELDS = ["email", "real_name"]

    objects = CustomUserManager()

    def save(self, *args, **kwargs):
        # E-mail is stored lower-case so uniqueness is effectively case-insensitive.
        if self.email:
            self.email = self.email.strip().lower()
        # `status` is the source of truth; a disabled user can never log in.
        # (QuerySet.update() bypasses save(); always change status via save().)
        self.is_active = self.status != UserStatus.DISABLED
        super().save(*args, **kwargs)

    def get_full_name(self):
        return self.real_name

    def get_short_name(self):
        return self.real_name

    def has_role(self, code):
        return self.roles.filter(code=code).exists()

    def __str__(self):
        return self.username


class UserRole(models.Model):
    """Many-to-many between users and roles (DesignDocument 4.1).

    The design lists a composite key (user_id, role_id). Django 5.0/5.1 has no composite
    primary keys, so we use an auto id plus a unique constraint on the pair, which is
    equivalent for integrity.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "role"], name="uniq_user_role"),
        ]

    def __str__(self):
        return f"{self.user_id}:{self.role_id}"


class AdminAuditLog(models.Model):
    """Records administrator changes to users, roles, departments and flows (DesignDocument 4.4).

    Insert-only by convention: the service layer has no update/delete path and the
    Django admin is read-only. `operator` is NULL for system actions such as seeding.
    """

    operator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="admin_audit_entries",
    )
    target_type = models.CharField(max_length=64)
    # CharField because targets are of different model types.
    target_id = models.CharField(max_length=64, blank=True)
    action = models.CharField(max_length=64)
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["target_type", "target_id"], name="auditlog_target_idx"),
            models.Index(fields=["created_at"], name="auditlog_created_idx"),
        ]

    def __str__(self):
        return f"{self.action} {self.target_type}:{self.target_id}"
