from flask import (
    render_template, 
    url_for, redirect, 
    request, 
    session)

import secrets
from datetime import datetime, timedelta, timezone
from werkzeug.security import generate_password_hash

from src.schemas.registration_schema import (
    validate_user_data_type,
    validate_user_rules
)

from src.services.registration_service import (registration, validate_verification_code)
from src.services.email_service import send_verification_email


def handle_registration_step(step, registration_data):
    """Retrieve and render the requested registration stage."""

    if step not in (1, 2, 3, 4):
        step = 1

    # Prevent skipping incomplete stages.
    if step > 1 and not registration_data.get("user_data"):
        step = 1

    elif step > 2 and not registration_data.get("membership"):
        step = 2

    elif step > 3 and not registration_data.get("fitness"):
        step = 3

    # Retrieve previously submitted data for the requested stage.
    if step == 1:
        form_data = registration_data.get("user_data", {})

    elif step == 2:
        form_data = registration_data.get("membership", {})

    elif step == 3:
        form_data = registration_data.get("fitness", {})

    else:
        form_data = registration_data

    return render_template(
        "signup.html",
        step=step,
        registration_data=form_data
    )


def handle_user_details(registration_data):
    """Validate and store user details before advancing to stage 2."""

    user_data = request.form.to_dict()
    user_data.pop("step", None)

    # Validate data types before applying registration rules.
    valid = validate_user_data_type(user_data)

    if valid:
        valid, error = validate_user_rules(user_data)

    else:
        error = "Invalid user details."

    if not valid:
        return render_template(
            "signup.html",
            step=1,
            error=error,
            registration_data=user_data
        )

    # Hash password and remove plaintext credentials to store in cookie.
    user_data["password_hash"] = generate_password_hash(user_data["password"])

    user_data.pop("password")
    user_data.pop("confirm_password")

    registration_data["user_data"] = user_data
   
   # Create verification data and store in session
    code = str(secrets.randbelow(900000) + 100000)
    expiry = datetime.now(timezone.utc) + timedelta(minutes=2)
    
    registration_data["email_verification"] = {
        "email": user_data["email"],
        "code": code,
        "expires_at": expiry,
        "attempts": 0,
        "verified": False}
    
    send_verification_email(user_data["email"], code)

    session["registration_data"] = registration_data

    return redirect(url_for("signup.verify_email"))


def handle_membership_selection(registration_data):
    """Validate and store membership selection before advancing to stage 3."""

    # Ensure the previous stage has been completed.
    if not registration_data.get("user_data"):
        return redirect(url_for("signup.signup", step=1))

    membership_data = {
        "plan": request.form.get("membership_plan")
    }

    if membership_data["plan"] not in ("standard", "plus", "premium"):
        return render_template(
            "signup.html",
            step=2,
            error="Please select a membership plan.",
            registration_data=membership_data
        )

    registration_data["membership"] = membership_data
    session["registration_data"] = registration_data

    return redirect(url_for("signup.signup", step=3))


def handle_fitness_survey(registration_data):
    """Store fitness survey responses before advancing to stage 4."""

    # Ensure previous stages have been completed.
    if not registration_data.get("user_data"):
        return redirect(url_for("signup.signup", step=1))

    if not registration_data.get("membership"):
        return redirect(url_for("signup.signup", step=2))

    fitness_data = request.form.to_dict()
    fitness_data.pop("step", None)

    # Retrieve all values from multiple-selection fields.
    fitness_data["exercise_types"] = request.form.getlist("exercise_types")
    fitness_data["classes"] = request.form.getlist("classes")

    registration_data["fitness"] = fitness_data
    session["registration_data"] = registration_data

    return redirect(url_for("signup.signup", step=4))


def handle_confirmation(registration_data):
    """Submit completed registration and handle the service response."""

    # Ensure all previous stages have been completed.
    if not registration_data.get("user_data"):
        return redirect(url_for("signup.signup", step=1))

    if not registration_data.get("membership"):
        return redirect(url_for("signup.signup", step=2))

    if not registration_data.get("fitness"):
        return redirect(url_for("signup.signup", step=3))

    registration_data["advertising_consent"] = (
        request.form.get("advertising_consent") == "yes"
    )

    result = registration(registration_data)

    # Return the user to the relevant stage if registration fails.
    if not result["success"]:

        failed_step = result["step"]

        if failed_step == 1:
            form_data = registration_data["user_data"]

        elif failed_step == 2:
            form_data = registration_data["membership"]

        else:
            form_data = registration_data["fitness"]

        return render_template(
            "signup.html",
            step=failed_step,
            error="Registration could not be completed. Please try again.",
            registration_data=form_data
        )

    # Clear registration data following successful registration.
    session.pop("registration_data", None)

    return redirect(url_for("signup.registration_success"))


def handle_email_verification(registration_data):
    """Process email verification and return the outcome."""

    code = request.form.get("verification_code", "")
    result = validate_verification_code(registration_data, code)

    verification_data = registration_data["email_verification"]

    if result == "verified":
        verification_data["verified"] = True
        verification_data.pop("code", None)
        session["registration_data"] = registration_data

        return "verified"

    if result == "invalid":
        verification_data["attempts"] += 1

        if verification_data["attempts"] < 3:
            session["registration_data"] = registration_data
            return "invalid"

        result = "locked"

    session.pop("registration_data", None)

    return result