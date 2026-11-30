import os
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase, override_settings

from apps.accounts.constants import DEFAULT_DEPARTMENTS, DEFAULT_ROLES, RoleCode
from apps.accounts.models import AdminAuditLog, Department, Role, UserRole
from apps.accounts.services.seeding import DEMO_ACCOUNTS

User = get_user_model()
DEMO_PW = "Local-Dev-Pass-2026"


def run_seed(*args, env=None):
    out = StringIO()
    # clear=False keeps the rest of the environment; `env` adds/overrides values.
    with mock.patch.dict(os.environ, env or {}, clear=False):
        call_command("seed", *args, stdout=out)
    return out.getvalue()


class CoreSeedTests(TestCase):
    def test_creates_departments_and_roles(self):
        run_seed()
        self.assertEqual(
            set(Department.objects.values_list("name", flat=True)), set(DEFAULT_DEPARTMENTS)
        )
        self.assertEqual(
            set(Role.objects.values_list("code", flat=True)), {code for code, _ in DEFAULT_ROLES}
        )

    def test_core_seed_is_idempotent(self):
        run_seed()
        run_seed()
        run_seed()
        self.assertEqual(Department.objects.count(), len(DEFAULT_DEPARTMENTS))
        self.assertEqual(Role.objects.count(), len(DEFAULT_ROLES))

    def test_core_seed_does_not_overwrite_renamed_role(self):
        run_seed()
        Role.objects.filter(code=RoleCode.FINANCE).update(name="Custom finance name")
        run_seed()
        self.assertEqual(Role.objects.get(code=RoleCode.FINANCE).name, "Custom finance name")

    def test_core_seed_creates_no_users(self):
        run_seed()
        self.assertEqual(User.objects.count(), 0)


@override_settings(DEBUG=True)
class DemoSeedTests(TestCase):
    def test_creates_all_demo_accounts_with_roles_and_departments(self):
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        self.assertEqual(User.objects.count(), len(DEMO_ACCOUNTS))
        head = User.objects.get(username="demo_head_rd")
        self.assertTrue(head.has_role(RoleCode.DEPT_HEAD))
        self.assertEqual(Department.objects.get(name="R&D").head_user, head)
        self.assertEqual(Department.objects.get(name="Marketing").head_user.username, "demo_head_mkt")
        self.assertTrue(User.objects.get(username="demo_admin").has_role(RoleCode.ADMIN))
        self.assertIsNone(User.objects.get(username="demo_ceo").department)
        self.assertTrue(User.objects.get(username="demo_employee").check_password(DEMO_PW))

    def test_demo_users_are_active_status(self):
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        self.assertFalse(User.objects.exclude(status="active").exists())

    def test_demo_seed_is_idempotent(self):
        env = {"DEMO_ACCOUNT_PASSWORD": DEMO_PW}
        run_seed("--demo", env=env)
        run_seed("--demo", env=env)
        run_seed("--demo", env=env)
        self.assertEqual(User.objects.count(), len(DEMO_ACCOUNTS))
        self.assertEqual(UserRole.objects.count(), len(DEMO_ACCOUNTS))
        self.assertEqual(AdminAuditLog.objects.filter(action="seed_demo_user").count(), len(DEMO_ACCOUNTS))

    def test_rerun_never_resets_existing_password(self):
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        user = User.objects.get(username="demo_employee")
        user.set_password("Changed-By-User-2026")
        user.save()
        # Restart with a different env password: must not touch the existing user.
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": "Another-Pass-2026"})
        user.refresh_from_db()
        self.assertTrue(user.check_password("Changed-By-User-2026"))
        self.assertFalse(user.check_password("Another-Pass-2026"))
        self.assertFalse(user.check_password(DEMO_PW))

    def test_rerun_does_not_restore_roles_or_head_changed_by_admin(self):
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        finance = User.objects.get(username="demo_finance")
        UserRole.objects.filter(user=finance).delete()
        rd = Department.objects.get(name="R&D")
        other = User.objects.get(username="demo_employee")
        rd.head_user = other
        rd.save()
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        self.assertEqual(UserRole.objects.filter(user=finance).count(), 0)
        rd.refresh_from_db()
        self.assertEqual(rd.head_user, other)

    def test_rerun_does_not_delete_other_business_users(self):
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        real = User.objects.create_user("real_user", "real@corp.test", "Real-Pass-2026", real_name="Real")
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        real.refresh_from_db()
        self.assertTrue(real.check_password("Real-Pass-2026"))

    def test_existing_username_or_email_is_skipped_not_overwritten(self):
        User.objects.create_user("demo_admin", "mine@corp.test", "Mine-Pass-2026", real_name="Not a demo")
        out = run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        mine = User.objects.get(username="demo_admin")
        self.assertEqual(mine.real_name, "Not a demo")
        self.assertTrue(mine.check_password("Mine-Pass-2026"))
        self.assertFalse(mine.has_role(RoleCode.ADMIN))
        self.assertIn("already present", out)

    def test_password_from_env_is_not_printed(self):
        out = run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW})
        self.assertNotIn(DEMO_PW, out)

    def test_random_password_generated_and_printed_once_when_unset(self):
        env = {"DEMO_ACCOUNT_PASSWORD": ""}
        out = run_seed("--demo", env=env)
        self.assertIn("Generated demo password", out)
        printed = out.split("shown only once): ")[1].split("\n")[0].strip()
        self.assertGreaterEqual(len(printed), 8)
        self.assertTrue(User.objects.get(username="demo_employee").check_password(printed))
        # Second run creates nothing, so no new password is printed or applied.
        out2 = run_seed("--demo", env=env)
        self.assertNotIn("Generated demo password", out2)
        self.assertTrue(User.objects.get(username="demo_employee").check_password(printed))

    def test_weak_env_password_is_rejected(self):
        with self.assertRaises(CommandError):
            run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": "short"})
        self.assertEqual(User.objects.count(), 0)

    def test_no_password_hardcoded_in_seed_sources(self):
        import inspect

        from apps.accounts.services import seeding

        src = inspect.getsource(seeding)
        self.assertNotIn("password=", src.replace("password=password", ""))
        self.assertNotIn(DEMO_PW, src)


class DemoSeedGuardTests(TestCase):
    @override_settings(DEBUG=False)
    def test_demo_refused_when_debug_off(self):
        with self.assertRaises(CommandError):
            run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW, "ALLOW_DEMO_SEED": ""})
        self.assertEqual(User.objects.count(), 0)
        # Core seed data was still created (it is always safe).
        self.assertEqual(Department.objects.count(), len(DEFAULT_DEPARTMENTS))

    @override_settings(DEBUG=False)
    def test_demo_allowed_when_debug_off_but_explicitly_enabled(self):
        run_seed("--demo", env={"DEMO_ACCOUNT_PASSWORD": DEMO_PW, "ALLOW_DEMO_SEED": "true"})
        self.assertEqual(User.objects.count(), len(DEMO_ACCOUNTS))
