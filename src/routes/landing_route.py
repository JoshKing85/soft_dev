from flask import Blueprint, render_template, session, make_response

landing_bp = Blueprint("landing", __name__)

@landing_bp.route("/")
def landing():
    session.clear()

    response = make_response(render_template("landing.html"))
    response.delete_cookie("access_token")

    return response