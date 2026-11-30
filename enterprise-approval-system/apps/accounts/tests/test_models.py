from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.accounts.constants import RoleCode, UserStatus
from apps.accounts.models import Department, Role, UserRole

User = get_user_model()


def make_user(username="alice", email="alice@example.com", **kwargs):
    kwargs.setdefault("real_name", "Alice")
    return User.objects.create_user(username=username, email=email, password="pw-not-used-12345", **kwargs)


class UserModelTests(TestCase):
    def test_new_user_defaults_to_pending(self):
        self.assertEqual(make_user().status, UserStatus.PENDING)

    def test_username_must_be_unique(self):
        make_user()
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_user(username="alice", email="other@example.com")

    def test_email_must_be_unique(self):
        make_user()
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_user(username="bob", email="alice@example.com")

    def test_email_uniqueness_is_case_insensitive(self):
        make_user(email="Alice@Example.com")
        self.assertEqual(User.objects.get(username="alice").email, "alice@example.com")
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_user(username="bob", email="ALICE@example.COM")

    def test_disabled_status_deactivates_user_and_reactivation_restores(self):
        user = make_user()
        self.assertTrue(user.is_active)
        user.status = UserStatus.DISABLED
        user.save()
        user.refresh_from_db()
        self.assertFalse(user.is_active)
        user.status = UserStatus.ACTIVE
        user.save()
        user.refresh_from_db()
        self.assertTrue(user.is_active)

    def test_pending_user_stays_active_for_login(self):
        # Pending users may log in (they only see an "awaiting approval" page, Stage 2).
        self.assertTrue(make_user().is_active)

    def test_create_superuser_is_active_status(self):
        admin = User.objects.create_superuser("root", "root@example.com", "pw-not-used-12345", real_name="Root")
        self.assertEqual(admin.status, UserStatus.ACTIVE)
        self.assertTrue(admin.is_superuser)

    def test_full_name_is_real_name(self):
        self.assertEqual(make_user(real_name="薛哲丽").get_full_name(), "薛哲丽")

    def test_has_role(self):
        user = make_user()
        role = Role.objects.create(code=RoleCode.FINANCE, name="Finance approver")
        self.assertFalse(user.has_role(RoleCode.FINANCE))
        UserRole.objects.create(user=user, role=role)
        self.assertTrue(user.has_role(RoleCode.FINANCE))
        self.assertFalse(user.has_role(RoleCode.ADMIN))

    def test_user_can_hold_several_roles(self):
        user = make_user()
        for code in (RoleCode.EMPLOYEE, RoleCode.DEPT_HEAD):
            UserRole.objects.create(user=user, role=Role.objects.create(code=code, name=code))
        self.assertEqual(user.roles.count(), 2)


class OrganizationConstraintTests(TestCase):
    def test_department_name_unique(self):
        Department.objects.create(name="R&D")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Department.objects.create(name="R&D")

    def test_role_code_unique(self):
        Role.objects.create(code="x", name="X")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Role.objects.create(code="x", name="Another X")

    def test_user_role_pair_unique(self):
        user = make_user()
        role = Role.objects.create(code="x", name="X")
        UserRole.objects.create(user=user, role=role)
        with self.assertRaises(IntegrityError), transaction.atomic():
            UserRole.objects.create(user=user, role=role)

    def test_department_head_is_optional_and_cleared_when_user_deleted(self):
        user = make_user()
        dept = Department.objects.create(name="R&D", head_user=user)
        self.assertEqual(dept.head_user, user)
        user.delete()
        dept.refresh_from_db()
        self.assertIsNone(dept.head_user)

    def test_department_with_members_cannot_be_deleted(self):
        dept = Department.objects.create(name="R&D")
        make_user(department=dept)
        from django.db.models import ProtectedError

        with self.assertRaises(ProtectedError):
            dept.delete()
