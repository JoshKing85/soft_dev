
from flask import Blueprint, render_template, request, session, redirect, url_for
from src.middleware.reg_limiter import reg_limiter
from src.middleware.reg_form_validator import validate_registration_form
from src.handlers.registration_handler import (
    handle_registration_step, 
    handle_user_details, 
    handle_membership_selection,
    handle_fitness_survey,
    handle_confirmation)


signup_bp = Blueprint("signup", __name__)


@signup_bp.route("/sign-up", methods=["GET", "POST"])
@reg_limiter.limit("10 per minute", methods=["POST"])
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



@signup_bp.route("/registration-success")
def registration_success():

    return render_template("registration_success.html")
