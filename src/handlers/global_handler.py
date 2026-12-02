from flask import render_template
from jinja2.exceptions import TemplateNotFound
import psycopg
from werkzeug.routing import BuildError
from werkzeug.exceptions import NotFound, InternalServerError
from pymongo.errors import ServerSelectionTimeoutError, AutoReconnect


# Template handler
def register_template_handler(app):
    """Register the exception handler for missing HTML templates."""

    @app.errorhandler(TemplateNotFound)
    def handle_template_error(error):
        """Log missing templates and return a 500 internal server error."""

        app.logger.exception("HTML template not found")

        return render_template("500.html"), 500


# PostgreSQL handler
def register_postgres_connection_handler(app):
    """Register the exception handler for PostgreSQL operational failures."""

    @app.errorhandler(psycopg.OperationalError)
    def handle_postgres_connection_error(error):
        """Log PostgreSQL operational failures and return a 503 response."""

        app.logger.exception("PostgreSQL operation failed")

        return render_template("503.html"), 503


# MongoDB connection handler
def register_mongo_connection_handler(app):
    """Register the exception handler for MongoDB connection timeouts."""

    @app.errorhandler(ServerSelectionTimeoutError)
    def handle_mongo_connection_error(error):
        """Log MongoDB connection timeouts and return a 503 response."""

        app.logger.exception("MongoDB connection timed out")

        return render_template("503.html"), 503


# Bad request handler
def register_bad_request_handler(app):
    """Register the exception handler for invalid client requests."""

    @app.errorhandler(400)
    def handle_bad_request(error):
        """Log invalid requests and return a 400 response."""

        app.logger.exception("Invalid client request: %s", error)

        return render_template("400.html"), 400


# Build error handler
def register_build_error_handler(app):
    """Register the exception handler for URL construction failures."""

    @app.errorhandler(BuildError)
    def handle_build_error(error):
        """Log URL construction failures and return a 500 response."""

        app.logger.exception("URL construction failed")

        return render_template("500.html"), 500


# Not found handler
def register_not_found_handler(app):
    """Register the exception handler for unavailable routes or resources."""

    @app.errorhandler(NotFound)
    def handle_not_found(error):
        """Log unavailable routes or resources and return a 404 response."""

        app.logger.warning("Requested resource not found: %s", error)

        return render_template("404.html"), 404


# Internal server error handler
def register_server_error(app):
    """Register the fallback handler for internal server errors."""

    @app.errorhandler(InternalServerError)
    def handle_server_error(error):
        """Return a 500 response for internal server errors."""

        app.logger.error("Internal server error: %s", error)

        return render_template("500.html"), 500


# MongoDB network handler
def register_mongo_network_handler(app):
    """Register the exception handler for MongoDB connection interruptions."""

    @app.errorhandler(AutoReconnect)
    def handle_mongo_network_error(error):
        """Log MongoDB connection interruptions and return a 503 response."""

        app.logger.exception("MongoDB connection interrupted")

        return render_template("network_error.html"), 503