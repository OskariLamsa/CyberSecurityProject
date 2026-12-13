import secrets

from cryptography.fernet import Fernet


def main():
    django_key = secrets.token_urlsafe(50)
    hmac_key = secrets.token_bytes(32)
    encryption_key = Fernet.generate_key()

    print("DJANGO_SECRET_KEY=" + django_key)
    print("VOTER_HMAC_KEY=" + hmac_key.hex())
    print("VOTER_ENCRYPTION_KEY=" + encryption_key.decode("utf-8"))


if __name__ == "__main__":
    main()