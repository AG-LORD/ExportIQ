from cryptography.fernet import Fernet, InvalidToken

from .config import get_settings


class CredentialEncryptionError(RuntimeError):
    pass


def _fernet() -> Fernet:
    key = get_settings().gmail_token_encryption_key
    if not key:
        raise CredentialEncryptionError(
            "GMAIL_TOKEN_ENCRYPTION_KEY is required to store Gmail credentials."
        )
    try:
        return Fernet(key.encode())
    except (TypeError, ValueError) as exc:
        raise CredentialEncryptionError(
            "GMAIL_TOKEN_ENCRYPTION_KEY is invalid."
        ) from exc


def encrypt_secret(value: str) -> bytes:
    return _fernet().encrypt(value.encode())


def decrypt_secret(value: bytes) -> str:
    try:
        return _fernet().decrypt(value).decode()
    except (InvalidToken, UnicodeDecodeError) as exc:
        raise CredentialEncryptionError(
            "Stored Gmail credentials could not be decrypted."
        ) from exc
