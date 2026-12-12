import hashlib
import hmac

from django.conf import settings
from cryptography.fernet import Fernet

def generate_voter_fingerprint(user_id, question_id):
    """
    Generate a deterministic, question-specific HMAC fingerprint
    for an employee.

    The same employee gets the same fingerprint for the same
    question, but a different fingerprint for another question.
    """

    message = (
        f"poll-voter:v1:question:{question_id}:user:{user_id}"
    ).encode("utf-8")

    key = bytes.fromhex(settings.VOTER_HMAC_KEY)

    return hmac.new(
        key,
        message,
        hashlib.sha256
    ).hexdigest()


def encrypt_user_id(user_id):
    """
    Encrypt an employee ID using Fernet.
    """

    fernet = Fernet(
        settings.VOTER_ENCRYPTION_KEY.encode("utf-8")
    )

    return fernet.encrypt(
        str(user_id).encode("utf-8")
    ).decode("utf-8")


def decrypt_user_id(encrypted_user_id):
    """
    Decrypt an employee ID using Fernet.
    """

    fernet = Fernet(
        settings.VOTER_ENCRYPTION_KEY.encode("utf-8")
    )

    return fernet.decrypt(
        encrypted_user_id.encode("utf-8")
    ).decode("utf-8")
