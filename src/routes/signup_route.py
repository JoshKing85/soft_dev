
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from src.middleware.limiter import limiter
from src.middleware.reg_form_validator import validate_registration_form
from src.handlers.registration_handler import (
    handle_registration_step, 
    handle_user_details, 
    handle_membership_selection,
    handle_fitness_survey,
    handle_confirmation,
    handle_email_verification
    )


signup_bp = Blueprint("signup", __name__)


@signup_bp.route("/sign-up", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
@validate_registration_form
def signup():

    registration_data = session.get("registration_data", {})

    # GET: Display requested stage
    if request.method == "GET":

        step = request.args.get("step", 1, type=int)
        return handle_registration_step(step, registration_data)

        
    # POST: Process submitted form
    step = request.form.get("step", 1, type=int)
    
    if step == 1:
        return handle_user_details(registration_data)

    elif step == 2:
        return handle_membership_selection(registration_data)
        
    elif step == 3:
        return handle_fitness_survey(registration_data)


    elif step == 4:
        return handle_confirmation(registration_data)
        

    return redirect(url_for("signup.signup", step=1))




@signup_bp.route("/verify-email", methods=["GET", "POST"])
def verify_email():
    """Handle email verification requests."""

    registration_data = session.get("registration_data", {})
    verification_data = registration_data.get("email_verification")

    if not verification_data:
        return redirect(url_for("signup.signup", step=1))

    if verification_data["verified"]:
        return redirect(url_for("signup.signup", step=2))

    if request.method == "POST":
        result = handle_email_verification(registration_data)

        if result == "verified":
            return redirect(url_for("signup.signup", step=2))

        if result == "invalid":
            flash("Incorrect verification code.", "error")
            return render_template("confirm_email.html")

        flash("Verification expired or attempt limit reached. Please register again.", "error")
        return redirect(url_for("signup.signup", step=1))

    return render_template("confirm_email.html")

@signup_bp.route("/registration-success")
def registration_success():
    
    return render_template("registration_success.html")
