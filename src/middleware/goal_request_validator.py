
from functools import wraps
from flask import request, abort


# Fields required for each action
ACTION_FIELDS = {
    "create": {"action", "goal_type"},
    "update": {"action", "goal_type", "goal_id"},
    "delete": {"action", "goal_id"}
}

# Fields required when creating a goal
CREATE_FIELDS = {
    "classes": {"activity_target"},
    "weight": {
        "current_weight",
        "target_weight",
        "weight_unit",
        "duration"
    },
    "pb": {"pb_type"}
}

# Fields required when advancing a goal
UPDATE_FIELDS = {
    "classes": {"classes_progress"},
    "weight": {"current_weight"},
    "pb": {"pb_type"}
}

# Personal Best fields for each action
PB_CREATE_FIELDS = {
    "running": {"pb_current_time"},
    "rowing": {"pb_current_time"},
    "bench_press": {"pb_current_weight"},
    "pull_ups": {"pb_current_reps"}
}

PB_UPDATE_FIELDS = {
    "running": {"pb_current_time"},
    "rowing": {"pb_current_time"},
    "bench_press": {"pb_current_weight"},
    "pull_ups": {"pb_current_reps"}
}


# Validate the structure of Goals POST requests
def validate_goal_request(f):
    """Validate goal request structure and permitted fields."""
    @wraps(f)
    def wrapper(*args, **kwargs):

        if request.method != "POST":
            return f(*args, **kwargs)

        action = request.form.get("action")

        # Reject unknown actions
        if action not in ACTION_FIELDS:
            abort(400)

        # Start with required action fields
        allowed_fields = ACTION_FIELDS[action].copy()

        if action in ("create", "update"):

            goal_type = request.form.get("goal_type")

            field_map = (
                CREATE_FIELDS
                if action == "create"
                else UPDATE_FIELDS
            )

            # Reject unknown goal categories
            if goal_type not in field_map:
                abort(400)

            allowed_fields |= field_map[goal_type]

            # Add fields specific to Personal Best
            if goal_type == "pb":

                pb_type = request.form.get("pb_type")

                pb_field_map = (
                    PB_CREATE_FIELDS
                    if action == "create"
                    else PB_UPDATE_FIELDS
                )

                if pb_type not in pb_field_map:
                    abort(400)

                allowed_fields |= pb_field_map[pb_type]

        # Check submitted form structure
        submitted_fields = set(request.form.keys())

        # Reject missing or unexpected fields
        if submitted_fields != allowed_fields:
            abort(400)

        # Reject duplicate form keys
        if len(request.form) != len(submitted_fields):
            abort(400)

        return f(*args, **kwargs)

    return wrapper
