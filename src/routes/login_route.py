from flask import (
    Blueprint,
    render_template,
    request,
    url_for,
    session,
    redirect,
    current_app,
    make_response
)

from src.services.authentication_service import (
    auth_login,
    gen_token
)
from jwt.exceptions import PyJWTError


login_bp = Blueprint("login", __name__)


@login_bp.route("/login-page", methods=["GET", "POST"])
def login():
    """Handle login requests, establish authenticated sessions and issue JWTs."""

    if request.method == "GET":
        return render_template("login.html")

    elif request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        # Validate credentials and retrieve the authenticated user ID.
        user_id = auth_login(email, password)

        if user_id is not None:

            # Generate JWT token.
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

            session.clear()
            session["user_id"] = user_id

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

        return render_template(
            "login.html",
            error="Incorrect email or password"
        )