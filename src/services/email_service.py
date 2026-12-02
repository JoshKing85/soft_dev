import os
import requests
from dotenv import load_dotenv

load_dotenv()


def send_verification_email(email, code):
    """Send an email verification code and return whether Brevo accepted the request."""

    url = "https://api.brevo.com/v3/smtp/email"

    headers = {
        "api-key": os.environ["BREVO_API_KEY"],
        "Content-Type": "application/json"
    }

    data = {
        "sender": {
            "name": "VIA Health & Fitness",
            "email": os.environ["BREVO_SENDER_EMAIL"]
        },
        "to": [
            {"email": email}
        ],
        "subject": "VIA Health & Fitness - Email Verification",
        "textContent": f"Your six-digit verification code is: {code}."
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=10
        )

        return response.status_code == 201

    except requests.exceptions.RequestException:
        return False, "We are unable to verify your email at this time please try again later."