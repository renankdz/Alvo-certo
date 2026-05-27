from pathlib import Path
import json

from backend.security.export import export_leads_csv


def main():
    # demo user with permission
    user = {"id": 1, "name": "Admin", "roles": ["export:csv"]}
    filters = {"status": "novo"}

    path = export_leads_csv(user, filters)
    print("Export criado:", path)


if __name__ == "__main__":
    main()
