import requests
from backend.security.jwt_utils import decode_access_token, SECRET_KEY, ALGORITHM
import jwt

r = requests.post(
    "http://127.0.0.1:8000/auth/login",
    json={"email": "admin@alvo-certo.local", "password": "change-me-in-production"},
)
print("login", r.status_code)
print(r.text)
if r.status_code != 200:
    raise SystemExit(1)

token = r.json()["access_token"]
print("token len", len(token))
try:
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    print("jwt.decode payload:", payload)
except Exception as e:
    print("jwt.decode error:", type(e), e)

print("decode_access_token returned:", decode_access_token(token))
