from src.repositories.mongodb_repo import (
    insert_goal,
    get_user_goals,
    delete_goal,
    update_goal
)
from src.schemas.goals_schema import (
    validate_goal_data_type,
    validate_goal_rules,
    validate_advance_data_type,
    validate_advance_rules
)
from datetime import date, timedelta
from bson import ObjectId
from bson.errors import InvalidId


def get_current_model(user_id):
    """Retrieve active goals and construct their presentation models.

    Remove expired goals, calculate progress against individual targets
    and return a list of goals with calculated display values.
    """

    clean_up(user_id)

    goals = get_user_goals(user_id)

    for goal in goals:

        goal_type = goal["goal_type"]
        progress = None

        if goal_type == "classes":

            target = goal["activity_target"]
            completed = goal.get("classes_progress", 0)

            if target > 0:
                progress = (completed / target) * 100

        elif goal_type == "weight":

            start = goal.get("starting_weight")
            current = goal["current_weight"]
            target = goal["target_weight"]

            # Calculate progress relative to the original weight.
            if start is not None and start != target:
                progress = (
                    (start - current) / (start - target)
                ) * 100

        elif goal_type == "pb":

            pb_type = goal["pb_type"]

            if pb_type == "bench_press":

                start = goal.get("pb_start_weight")
                current = goal["pb_current_weight"]

                if start is not None and start > 0:

                    # Target a 15% increase in starting weight.
                    target = start * 1.15

                    progress = (
                        (current - start) / (target - start)
                    ) * 100

            elif pb_type == "pull_ups":

                start = goal.get("pb_start_reps")
                current = goal["pb_current_reps"]

                if start is not None and start > 0:

                    # Target a 15% increase in starting repetitions.
                    target = start * 1.15

                    progress = (
                        (current - start) / (target - start)
                    ) * 100

            elif pb_type in ["running", "rowing"]:

                start = goal.get("pb_start_time")
                current = goal["pb_current_time"]

                if start:

                    def to_seconds(value):
                        """Convert a formatted time string into seconds."""

                        hours, minutes, seconds = map(int, value.split(":"))
                        return hours * 3600 + minutes * 60 + seconds

                    start_seconds = to_seconds(start)
                    current_seconds = to_seconds(current)

                    # Target a 15% reduction in starting time.
                    target_seconds = start_seconds * 0.85

                    if start_seconds > 0:

                        progress = (
                            (start_seconds - current_seconds)
                            / (start_seconds - target_seconds)
                        ) * 100

        # Restrict displayed progress to between 0 and 100%.
        goal["progress_percent"] = (
            round(max(0, min(progress, 100)))
            if progress is not None
            else None
        )

        goal["display_target"] = target

    return goals


def clean_up(user_id):
    """Identify and delete goals that have exceeded their target date."""

    today = date.today()
    goals = get_user_goals(user_id)

    # Identify expired goals while retaining goals without a deadline.
    clean = [
        goal["_id"]
        for goal in goals
        if goal.get("target_date")
        and today > date.fromisoformat(goal["target_date"])
    ]

    for goal_id in clean:
        delete_goal(user_id, goal_id)


def create_goal(user_id, goal_data):
    """Validate goal creation data and prepare the goal for persistence.

    Establish target dates and starting values according to the goal type.
    Return a boolean indicating success and an associated user message.
    """

    if validate_goal_data_type(goal_data):
        if validate_goal_rules(goal_data):

            goal_type = goal_data["goal_type"]

            if goal_type == "classes":

                # Establish a four-week attendance period.
                goal_data["target_date"] = (
                    date.today() + timedelta(weeks=4)
                ).isoformat()

            elif goal_type == "weight":

                # Preserve starting weight for progress calculations.
                goal_data["starting_weight"] = goal_data["current_weight"]

                duration = goal_data["duration"]

                # Calculate the deadline using four-week months.
                goal_data["target_date"] = (
                    date.today() + timedelta(weeks=duration * 4)
                ).isoformat()

            elif goal_type == "pb":

                pb_type = goal_data["pb_type"]

                # Preserve the original personal best for progress tracking.
                if pb_type in ["running", "rowing"]:
                    goal_data["pb_start_time"] = goal_data["pb_current_time"]

                elif pb_type == "bench_press":
                    goal_data["pb_start_weight"] = goal_data["pb_current_weight"]

                elif pb_type == "pull_ups":
                    goal_data["pb_start_reps"] = goal_data["pb_current_reps"]

                # Distinguish successful insertion, duplication and failure.
                result = insert_goal(user_id, goal_data)

                if result:
                    return True, "Success! Your Goal is ready to track"

                elif result is False:
                    return False, (
                        f"Sorry, a goal for {goal_type} is already in progress. "
                        "Delete the goal to start a new journey"
                    )

                else:
                    return False, (
                        f"Sorry, we are currently unable to create your {goal_type} goal."
                        " Please try again later."
                    )

        else:
            return False, "Sorry, an invalid value has been given. Please try again."

    else:
        return False, "Sorry, an invalid data type has been given. Please try again."


def advance_goal(user_id, data):
    """Validate progress data and update the relevant goal field.

    Convert the goal identifier and submit the update to the repository.
    Return a boolean indicating success and an associated user message.
    """

    if not validate_advance_data_type(data):
        return False, "Invalid progress data type"

    if not validate_advance_rules(data):
        return False, "Invalid progress value"

    # Validate and convert the MongoDB document identifier.
    try:
        goal_id = ObjectId(data["goal_id"])

    except (KeyError, InvalidId, TypeError):
        return False, "Invalid goal ID"

    goal_type = data["goal_type"]

    # Select the appropriate progress field for the goal type.
    if goal_type == "classes":
        result = update_goal(
            user_id, goal_id, "classes_progress", data["classes_progress"]
        )

    elif goal_type == "weight":
        result = update_goal(
            user_id, goal_id, "current_weight", data["current_weight"]
        )

    elif goal_type == "pb":

        pb_type = data["pb_type"]

        if pb_type in ["running", "rowing"]:
            result = update_goal(
                user_id, goal_id, "pb_current_time", data["pb_current_time"]
            )

        elif pb_type == "bench_press":
            result = update_goal(
                user_id, goal_id, "pb_current_weight", data["pb_current_weight"]
            )

        elif pb_type == "pull_ups":
            result = update_goal(
                user_id, goal_id, "pb_current_reps", data["pb_current_reps"]
            )

        else:
            return False, "Invalid Personal Best activity"

    else:
        return False, "Invalid goal type"

    # Confirm that a goal belonging to the user was found.
    if result.matched_count == 0:
        return False, "Goal not found"

    return True, "Progress updated successfully"


def remove_goal(user_id, goal_id):
    """Validate the goal identifier and delete the specified goal.

    Return a boolean indicating success and an associated user message.
    """

    try:
        ob_id = ObjectId(goal_id)

    except (InvalidId, TypeError):
        return False, "Invalid goal ID"

    result = delete_goal(user_id, ob_id)

    if result.deleted_count == 1:
        return True, "Goal deleted successfully"

    return False, "Goal not found"