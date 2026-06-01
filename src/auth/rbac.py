"""Role-based access control definitions.

Three roles with a simple capability matrix. Permission checks are centralised
here so both the API dependencies and the dashboard can reuse them.
"""

from __future__ import annotations

from enum import Enum


class Role(str, Enum):
    """Application roles, ordered from most to least privileged."""

    ADMIN = "admin"        # full access incl. user mgmt, ETL, retraining
    ANALYST = "analyst"    # predictions, analytics, ranking, exports
    VIEWER = "viewer"      # read-only dashboards


class Permission(str, Enum):
    """Granular capabilities guarded by routes/UI."""

    VIEW_DASHBOARD = "view_dashboard"
    RUN_PREDICTION = "run_prediction"
    RUN_RANKING = "run_ranking"
    EXPORT_DATA = "export_data"
    TRIGGER_ETL = "trigger_etl"
    TRIGGER_TRAINING = "trigger_training"
    MANAGE_USERS = "manage_users"
    VIEW_MONITORING = "view_monitoring"


_ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.VIEWER: {
        Permission.VIEW_DASHBOARD,
        Permission.VIEW_MONITORING,
    },
    Role.ANALYST: {
        Permission.VIEW_DASHBOARD,
        Permission.VIEW_MONITORING,
        Permission.RUN_PREDICTION,
        Permission.RUN_RANKING,
        Permission.EXPORT_DATA,
    },
    Role.ADMIN: set(Permission),  # all permissions
}


def has_permission(role: str | Role, permission: Permission) -> bool:
    """Return whether ``role`` is granted ``permission``."""
    try:
        role_enum = Role(role)
    except ValueError:
        return False
    return permission in _ROLE_PERMISSIONS.get(role_enum, set())


def permissions_for(role: str | Role) -> list[str]:
    """List the permission names granted to a role."""
    try:
        role_enum = Role(role)
    except ValueError:
        return []
    return sorted(p.value for p in _ROLE_PERMISSIONS.get(role_enum, set()))
