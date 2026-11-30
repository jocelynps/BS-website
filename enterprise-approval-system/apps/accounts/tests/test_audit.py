from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.test import RequestFactory, TestCase

from apps.accounts.admin import AdminAuditLogAdmin
from apps.accounts.models import AdminAuditLog
from apps.accounts.services.audit import log_admin_action
from django.contrib import admin

User = get_user_model()


class AuditLogTests(TestCase):
    def setUp(self):
        self.operator = User.objects.create_user("op", "op@example.com", "pw-not-used-12345", real_name="Op")

    def test_log_entry_is_written(self):
        entry = log_admin_action(self.operator, "user", 7, "grant_role", {"role": "finance"})
        entry.refresh_from_db()
        self.assertEqual(entry.operator, self.operator)
        self.assertEqual(entry.target_type, "user")
        self.assertEqual(entry.target_id, "7")
        self.assertEqual(entry.action, "grant_role")
        self.assertEqual(entry.detail, {"role": "finance"})
        self.assertIsNotNone(entry.created_at)

    def test_system_actions_have_no_operator(self):
        entry = log_admin_action(None, "department", None, "seed")
        self.assertIsNone(entry.operator)
        self.assertEqual(entry.target_id, "")
        self.assertEqual(entry.detail, {})

    def test_operator_with_audit_history_cannot_be_deleted(self):
        log_admin_action(self.operator, "user", 1, "x")
        with self.assertRaises(ProtectedError):
            self.operator.delete()
        self.assertEqual(AdminAuditLog.objects.count(), 1)

    def test_admin_site_is_read_only_for_audit_log(self):
        model_admin = AdminAuditLogAdmin(AdminAuditLog, admin.site)
        request = RequestFactory().get("/")
        request.user = User.objects.create_superuser("root", "root@example.com", "pw-not-used-12345", real_name="Root")
        entry = log_admin_action(None, "user", 1, "x")
        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_change_permission(request, entry))
        self.assertFalse(model_admin.has_delete_permission(request, entry))
