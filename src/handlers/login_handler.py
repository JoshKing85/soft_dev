from flask import current_app, make_response, redirect, render_template, url_for
from jwt.exceptions import PyJWTError

from src.services.authentication_service import gen_token


def handle_login(user_id):
    """Generate JWT and return the authenticated dashboard response."""

    try:
        token = gen_token(
            user_id,
            current_app.config["JWT_SECRET_KEY"]
        )

    except (PyJWTError, TypeError, ValueError):
        current_app.logger.exception("JWT generation failed")

        return render_template(
            "login.html",
            error="Authentication is temporarily unavailable."
        ), 500

    response = make_response(
        redirect(url_for("dashboard.dashboard"))
    )

    # Attach JWT as a secure, HttpOnly browser cookie.
    response.set_cookie(
        "access_token",
        token,
        httponly=True,
        secure=True,
        samesite="Lax",
        max_age=3600
    )

    return response