import secrets

from cryptography.fernet import Fernet

def main():
    hmac_key = secrets.token_bytes(32)
    encryption_key = Fernet.generate_key()

    print("HMAC key:", hmac_key.hex())
    print("Encryption key:", encryption_key.decode())

if __name__ == "__main__":
    main()