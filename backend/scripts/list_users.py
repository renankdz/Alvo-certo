from backend.app.db import get_session_factory
from backend.app.models import User

Session = get_session_factory()
with Session() as s:
    users = s.query(User).all()
    print(len(users))
    for u in users:
        print(u.id, u.email, u.role_id, u.is_active)
