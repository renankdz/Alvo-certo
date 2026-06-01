"""Seed script to initialize roles and a test admin user."""

import argparse
import json
import os
from datetime import datetime

from backend.app.db import get_session_factory
from backend.app.models import Role, User
from backend.security.password import hash_password

DEFAULT_ADMIN_EMAIL = "comercial@mercam.com.br"
DEFAULT_ADMIN_PASSWORD = "Victor147"
LEGACY_ADMIN_EMAIL = "admin@alvo-certo.local"


def parse_args():
    parser = argparse.ArgumentParser(
        description="Seed default roles and an admin user."
    )
    parser.add_argument(
        "--admin-email",
        default=os.getenv("ADMIN_EMAIL", DEFAULT_ADMIN_EMAIL),
        help="Email address for the seeded admin user.",
    )
    parser.add_argument(
        "--admin-password",
        default=os.getenv("ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD),
        help="Password for the seeded admin user.",
    )
    return parser.parse_args()


def seed_roles():
    """Create default roles with permissions."""
    SessionFactory = get_session_factory()

    with SessionFactory() as session:
        if session.query(Role).count() > 0:
            print("Roles already exist. Skipping seed.")
            return

        roles_data = [
            {
                "name": "admin",
                "description": "Administrator with full access",
                "permissions": [
                    "leads:view",
                    "leads:update",
                    "leads:view_all",
                    "leads:edit_all",
                    "prospection:run",
                    "analytics:view",
                    "admin:health",
                    "export:csv",
                    "users:manage",
                    "api:configure",
                ],
            },
            {
                "name": "commercial_manager",
                "description": "Commercial manager - views all leads and analytics, exports reports",
                "permissions": [
                    "leads:view",
                    "leads:update",
                    "leads:view_all",
                    "leads:edit_all",
                    "analytics:view",
                    "export:csv",
                    "reports:view",
                ],
            },
            {
                "name": "sales",
                "description": "Salesperson - views and edits assigned leads",
                "permissions": [
                    "leads:view",
                    "leads:update",
                    "leads:view_assigned",
                    "leads:edit_assigned",
                    "notes:add",
                ],
            },
            {
                "name": "read_only",
                "description": "Read-only access to dashboards and reports",
                "permissions": ["dashboards:view", "reports:view", "analytics:view"],
            },
        ]

        for role_data in roles_data:
            role = Role(
                name=role_data["name"],
                description=role_data["description"],
                permissions=json.dumps(role_data["permissions"]),
            )
            session.add(role)
            print(f"Created role: {role_data['name']}")

        session.commit()
        print("Roles created successfully!")


def seed_admin_user(admin_email: str, admin_password: str):
    """Create or update the admin user with the chosen credentials."""
    SessionFactory = get_session_factory()

    with SessionFactory() as session:
        admin = session.query(User).filter(User.email == admin_email).one_or_none()
        if admin:
            print("Admin user already exists. Skipping seed.")
            return

        legacy_admin = (
            session.query(User).filter(User.email == LEGACY_ADMIN_EMAIL).one_or_none()
        )
        if legacy_admin:
            legacy_admin.email = admin_email
            legacy_admin.password_hash = hash_password(admin_password)
            legacy_admin.password_updated_at = datetime.utcnow()
            session.add(legacy_admin)
            session.commit()
            print(f"Updated legacy admin user to: {legacy_admin.email}")
            return

        admin_role = session.query(Role).filter(Role.name == "admin").one_or_none()
        if not admin_role:
            print("Admin role not found. Run seed_roles() first.")
            return

        admin_user = User(
            name="Administrador",
            email=admin_email,
            password_hash=hash_password(admin_password),
            role_id=admin_role.id,
            is_active=True,
            mfa_enabled=False,
        )
        session.add(admin_user)
        session.commit()
        print(f"Admin user created: {admin_user.email}")

    if admin_password == DEFAULT_ADMIN_PASSWORD:
        print("⚠️  IMPORTANT: change the default password in production.")


if __name__ == "__main__":
    args = parse_args()
    print("🌱 Seeding database...")
    print(f"Using admin email: {args.admin_email}")
    seed_roles()
    seed_admin_user(args.admin_email, args.admin_password)
    print("✅ Database seeded successfully!")
