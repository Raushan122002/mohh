import hashlib
import secrets


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        parts = hashed_password.split('$')
        if len(parts) != 3:
            return False
        salt = parts[1]
        stored_hash = parts[2]
        
        hash_obj = hashlib.pbkdf2_hmac('sha256', plain_password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return hash_obj.hex() == stored_hash
    except Exception as e:
        print(f"Password verify error: {e}")
        return False


def get_password_hash(password: str) -> str:
    try:
        salt = secrets.token_hex(16)
        hash_obj = hashlib.pbkdf2_hmac('sha256', password.encode('utf-8'), salt.encode('utf-8'), 100000)
        return f"pbkdf2_sha256${salt}${hash_obj.hex()}"
    except Exception as e:
        print(f"Password hash error: {e}")
        raise