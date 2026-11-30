"""Shared constants for the accounts app (role codes, default departments, user status)."""


class UserStatus:
    PENDING = "pending"
    ACTIVE = "active"
    DISABLED = "disabled"

    CHOICES = [
        (PENDING, "Pending"),
        (ACTIVE, "Active"),
        (DISABLED, "Disabled"),
    ]


class RoleCode:
    """Role codes from DesignDocument section 4.1."""

    EMPLOYEE = "employee"
    DEPT_HEAD = "dept_head"
    FINANCE = "finance"
    ENTERPRISE_HEAD = "enterprise_head"
    ADMIN = "admin"


# (code, display name) — seeded by `manage.py seed`.
DEFAULT_ROLES = [
    (RoleCode.EMPLOYEE, "Ordinary employee"),
    (RoleCode.DEPT_HEAD, "Department head"),
    (RoleCode.FINANCE, "Finance approver"),
    (RoleCode.ENTERPRISE_HEAD, "Enterprise head"),
    (RoleCode.ADMIN, "System administrator"),
]

# DesignDocument section 2.2 requires at least these three departments.
DEFAULT_DEPARTMENTS = ["R&D", "Marketing", "Finance"]
