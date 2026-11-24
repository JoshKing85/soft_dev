
from flask import (
    Blueprint,
    request,
    render_template,
    url_for,
    session,
    redirect,
    abort,
    flash,
    current_app
)

from src.middleware.jwt_auth import validate_jwt
from src.middleware.goal_request_validator import validate_goal_request
from datetime import date, timedelta

from src.services.goal_service import (
    get_current_model,
    create_goal,
    advance_goal,
    remove_goal
)



goals_bp = Blueprint("goals", __name__)


@goals_bp.route("/goals", methods=["GET", "POST"])
@validate_jwt
@validate_goal_request
def goals():

    # Authentication guard
    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for("login.login"))

    # Handle goal creation and updates
    if request.method == "POST":

        action = request.form.get("action")

        if action == "create":
            success, message = create_goal(user_id, request.form.to_dict())
            if success:
                flash(message, "success")
            else:
                flash(message, "error")

        elif action == "update":

            success, message = advance_goal(user_id, request.form.to_dict())
            flash(message, "success" if success else "error")

        elif action == "delete":
            
            success, message = remove_goal(user_id, request.form.get("goal_id"))
            flash(message, "success" if success else "error")
            
        else:
            abort(400)

        return redirect(url_for("goals.goals"))

    # Calculate 30-day goal period
    start_date = date.today()
    end_date = start_date + timedelta(days=30)
    
    

    # Retrieve presentation models
    try:
        current_model = get_current_model(user_id)
    except Exception:
        current_app.logger.exception("Current goals retrieval failed")
        current_model = None
        

    # Render Goals page
    return render_template(
        "goals.html",
        current=current_model,
        start_date=start_date,
        end_date=end_date
    )
