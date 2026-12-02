from flask import (
    Blueprint,
    render_template,
    request,
    url_for,
    session,
    redirect,
    current_app,
    make_response,
    flash
)

from src.services.authentication_service import (
    auth_login,
    gen_token
)
from src.services.two_factor_service import (
    generate_qr_code,
    generate_secret,
    verify_totp,

)
from src.handlers.login_handler import handle_login

from jwt.exceptions import PyJWTError
from src.middleware.limiter import limiter


login_bp = Blueprint("login", __name__)


@login_bp.route("/login-page", methods=["GET", "POST"])
@limiter.limit("3 per minute", methods=["POST"])
def login():
    """Validate login credentials and redirect to two-factor authentication."""

    if request.method == "GET":
        return render_template("login.html")

    elif request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        # Validate credentials and retrieve authentication details.
        result = auth_login(email, password)

        if result is not None:
            user_id, two_factor_enabled = result

            session.clear()
            session["user_id"] = user_id
            session["two_factor_enabled"] = two_factor_enabled

            return redirect(url_for("login.two_fa"))

        return render_template(
            "login.html",
            error="Incorrect email or password"
        )



@login_bp.route("/two-factor-auth", methods=["GET", "POST"])
def two_fa():
    """Handle two-factor enrolment and verification."""

    user_id = session.get("user_id")
    two_factor_enabled = session.get("two_factor_enabled")

    if user_id is None or two_factor_enabled is None:
        return redirect(url_for("login.login"))

    if request.method == "GET":
        return render_template(
            "two_factor_authentication.html",
            two_factor_enabled=two_factor_enabled
        )

    if request.method == "POST":

        action = request.form.get("action")

        if action == "enable" and not two_factor_enabled:

            qr_code = generate_qr_code(user_id, generate_secret())

            if qr_code:
                return render_template(
                    "two_factor_authentication.html",
                    qr_code=qr_code,
                    two_factor_enabled=two_factor_enabled
                )

            flash("Unable to set up two-factor authentication. Please try again.", "error")
            return redirect(url_for("login.two_fa"))

        elif action == "verify":

            code = request.form.get("verification_code", "")

            if verify_totp(user_id, code, two_factor_enabled):
                session["two_factor_enabled"] = True
                return handle_login(user_id)

            flash("Invalid authenticator code. Please try again.", "error")

            return render_template(
                "two_factor_authentication.html",
                two_factor_enabled=two_factor_enabled,
                show_verification=True
            )

        elif action == "skip" and not two_factor_enabled:

            return handle_login(user_id)

        else:
            flash("Invalid authentication request.", "error")
            return redirect(url_for("login.two_fa"))