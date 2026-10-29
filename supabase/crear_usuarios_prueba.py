"""
Crea usuarios de prueba (usuario1 ... usuarioN) en Supabase Auth, ya
confirmados, para poder loguearse sin verificar el email.

El username viaja en user_metadata, así el trigger on_auth_user_created
crea el perfil igual que en un registro normal. Si un usuario ya existe,
se saltea.

Login: usuarioN@test.com / password123

Variables necesarias en el .env de la raíz (las mismas que los otros scripts):
  SUPABASE_SERVICE_ROLE_KEY y SUPABASE_URL (o NEXT_PUBLIC_SUPABASE_URL en web/.env.local)
"""

import os

import requests
from dotenv import load_dotenv

load_dotenv()
load_dotenv("web/.env.local")

SUPABASE_URL = (os.getenv("SUPABASE_URL") or os.getenv("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

CANTIDAD = 10
PASSWORD = "password123"

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json",
}


def main():
    for i in range(1, CANTIDAD + 1):
        username = f"usuario{i}"
        resp = requests.post(
            f"{SUPABASE_URL}/auth/v1/admin/users",
            headers=HEADERS,
            json={
                "email": f"{username}@test.com",
                "password": PASSWORD,
                "email_confirm": True,
                "user_metadata": {"username": username},
            },
            timeout=30,
        )
        if resp.ok:
            print(f"✓ {username}")
        elif resp.status_code == 422 and "already" in resp.text:
            print(f"· {username} ya existía")
        else:
            print(f"✗ {username}: {resp.status_code} {resp.text}")


if __name__ == "__main__":
    main()
