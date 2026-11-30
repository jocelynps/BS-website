# Database (implemented tables)

Implemented so far: Stage 1 (`accounts`). Other tables from DesignDocument section 4 arrive in later stages.

## accounts_user (extends Django `AbstractUser`)

| Column | Notes |
|---|---|
| id | primary key |
| username | unique (Django) |
| real_name | required |
| email | unique, stored lower-case |
| password | Django salted hash (PBKDF2) |
| department_id | nullable FK → department, `PROTECT` |
| status | `pending` (default) / `active` / `disabled`, indexed |
| is_active | derived: `status != disabled` |
| is_staff, is_superuser, last_login, date_joined | Django fields |
| created_at | set automatically |

## accounts_department
`id`, `name` (unique), `head_user_id` (nullable FK → user, `SET_NULL`).

## accounts_role
`id`, `code` (unique: employee, dept_head, finance, enterprise_head, admin), `name`.

## accounts_userrole
`id`, `user_id`, `role_id`, unique `(user_id, role_id)` constraint `uniq_user_role`. A user may hold several roles.

## accounts_adminauditlog
`id`, `operator_id` (nullable FK → user, `PROTECT`), `target_type`, `target_id`, `action`,
`detail` (JSON), `created_at`. Indexes: `(target_type, target_id)`, `created_at`.
Insert-only by convention: written only via `apps.accounts.services.audit.log_admin_action()`;
the Django admin shows it read-only.
