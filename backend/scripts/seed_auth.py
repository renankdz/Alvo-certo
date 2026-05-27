"""Seed script to initialize roles and a test admin user."""

import json
from backend.app.db import get_session_factory
from backend.app.models import Role, User
from backend.security.password import hash_password


def seed_roles():
    """Create default roles with permissions."""
    SessionFactory = get_session_factory()

    with SessionFactory() as session:
        # Check if roles already exist
        if session.query(Role).count() > 0:
            print("Roles already exist. Skipping seed.")
            return

        roles_data = [
            {
                "name": "admin",
                "description": "Administrator with full access",
                "permissions": [
                    "leads:view_all",
                    "leads:edit_all",
                    "export:csv",
                    "users:manage",
                    "api:configure",
                ],
            },
            {
                "name": "commercial_manager",
                "description": "Commercial manager - views all leads, exports reports",
                "permissions": [
                    "leads:view_all",
                    "leads:edit_all",
                    "export:csv",
                    "reports:view",
                ],
            },
            {
                "name": "sales",
                "description": "Salesperson - views and edits assigned leads",
                "permissions": [
                    "leads:view_assigned",
                    "leads:edit_assigned",
                    "notes:add",
                ],
            },
            {
                "name": "read_only",
                "description": "Read-only access to dashboards",
                "permissions": ["dashboards:view", "reports:view"],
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


def seed_admin_user():
    """Create a test admin user."""
    SessionFactory = get_session_factory()

    with SessionFactory() as session:
        # Check if admin exists
        admin = (
            session.query(User)
            .filter(User.email == "admin@alvo-certo.local")
            .one_or_none()
        )
        if admin:
            print("Admin user already exists. Skipping.")
            return

        # Get admin role
        admin_role = session.query(Role).filter(Role.name == "admin").one_or_none()
        if not admin_role:
            print("Admin role not found. Run seed_roles() first.")
            return

        # Create admin user
        admin_user = User(
            name="Administrador",
            email="admin@alvo-certo.local",
            password_hash=hash_password(
                "change-me-in-production"
            ),  # DEVE SER ALTERADA EM PRODUÇÃO
            role_id=admin_role.id,
            is_active=True,
            mfa_enabled=False,
        )
        session.add(admin_user)
        session.commit()
        print(f"Admin user created: {admin_user.email}")
        print("⚠️  IMPORTANT: Change password in production!")


if __name__ == "__main__":
    print("🌱 Seeding database...")
    seed_roles()
    seed_admin_user()
    print("✅ Database seeded successfully!")
