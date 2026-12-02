from flask import Flask
from flask_session import Session
from src.routes.landing_route import landing_bp
from src.routes.dev_page_route import development_bp
from src.routes.login_route import login_bp
from src.routes.signup_route import signup_bp
from src.routes.dashboard_route import dashboard_bp
from src.routes.goals_route import goals_bp
from src.handlers.global_handler import (
    register_template_handler,
    register_postgres_connection_handler,
    register_mongo_connection_handler,
    register_bad_request_handler,
    register_build_error_handler,
    register_mongo_network_handler,
    register_not_found_handler,
    register_server_error)

from database.mongo_db import (client, db)
from pymongo.errors import ServerSelectionTimeoutError, AutoReconnect

app = Flask(
    __name__,
    template_folder="src/templates",
    static_folder="src/static"
)

# JSON web token configs
app.secret_key = "temporary-development-key"
app.config["JWT_SECRET_KEY"] = app.secret_key

# Server-side session configs
app.config["SESSION_TYPE"] = "mongodb"
app.config["SESSION_MONGODB"] = client
app.config["SESSION_MONGODB_DB"] = db.name
app.config["SESSION_MONGODB_COLLECT"] = "sessions"

try:
    Session(app)
except (ServerSelectionTimeoutError, AutoReconnect) as e:
    app.logger.critical("Failed to initialise MongoDB session storage: %s", e)
    raise SystemExit(1)


# Routes registraition
app.register_blueprint(landing_bp)
app.register_blueprint(development_bp)
app.register_blueprint(login_bp)
app.register_blueprint(signup_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(goals_bp)

# Global handler registration
register_postgres_connection_handler(app)
register_mongo_connection_handler(app)
register_template_handler(app)
register_server_error(app)
register_bad_request_handler(app)
register_mongo_network_handler(app)
register_build_error_handler(app)
register_not_found_handler(app)


if __name__ == "__main__":
    app.run(debug=True)
