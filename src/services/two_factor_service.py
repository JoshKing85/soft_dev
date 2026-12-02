import pyotp
import qrcode
import base64
from io import BytesIO
from database.postgres_db import get_connection
from src.repositories.postgres_repo import (
    insert_secret, 
    get_user_email,
    get_totp_secret,
    enable_two_factor)

def generate_secret():
    """Generate a unique TOTP secret."""
    return pyotp.random_base32()


def generate_qr_code(user_id, secret):
    """Generate a QR code for authenticator enrolment."""

    connection = get_connection()

    try:
        email = get_user_email(user_id, connection)

        if email is None:
            return None

        uri = pyotp.TOTP(secret).provisioning_uri(
            name=email,
            issuer_name="VIA Health & Fitness"
        )

        qr = qrcode.make(uri)

        buffer = BytesIO()
        qr.save(buffer, format="PNG")

        if insert_secret(user_id, secret, connection):
            connection.commit()
            return base64.b64encode(buffer.getvalue()).decode("utf-8")

        return None

    finally:
        try:
            connection.rollback()
        finally:
            connection.close()
                

def verify_totp(user_id, code, two_factor_enabled):
    """Verify the authenticator code and enable 2FA if required."""

    connection = get_connection()

    try:
        secret = get_totp_secret(user_id, connection)

        if secret is None:
            return False

        if not pyotp.TOTP(secret).verify(code):
            return False

        if not two_factor_enabled:
            if not enable_two_factor(user_id, secret, connection):
                return False

            connection.commit()

        return True

    finally:
        try:
            connection.rollback()
        finally:
            connection.close()


    