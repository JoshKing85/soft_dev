from src.repositories.mongodb_repo import(
    insert_goal, 
    get_user_goals, 
    delete_goal,
    update_goal)
from src.schemas.goals_schema import(
    validate_goal_data_type, 
    validate_goal_rules, 
    validate_advance_data_type,
    validate_advance_rules)
from datetime import date, timedelta
from bson import ObjectId
from bson.errors import InvalidId


# Current models for goal service and goal life cycles clean
def get_current_model(user_id):

    # Remove expired goals
    clean_up(user_id)

    goals = get_user_goals(user_id)

    # Calculate all progress of goals and add as key-value pair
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

                    target = start * 1.15

                    progress = (
                        (current - start) / (target - start)
                    ) * 100

            elif pb_type == "pull_ups":

                start = goal.get("pb_start_reps")
                current = goal["pb_current_reps"]

                if start is not None and start > 0:

                    target = start * 1.15

                    progress = (
                        (current - start) / (target - start)
                    ) * 100

            elif pb_type in ["running", "rowing"]:

                start = goal.get("pb_start_time")
                current = goal["pb_current_time"]

                if start:

                    def to_seconds(value):
                        hours, minutes, seconds = map(int, value.split(":"))
                        return hours * 3600 + minutes * 60 + seconds

                    start_seconds = to_seconds(start)
                    current_seconds = to_seconds(current)

                    target_seconds = start_seconds * 0.85

                    if start_seconds > 0:

                        progress = (
                            (start_seconds - current_seconds)
                            / (start_seconds - target_seconds)
                        ) * 100

        # Restrict display progress to 0–100%
        goal["progress_percent"] = (
            round(max(0, min(progress, 100)))
            if progress is not None
            else None
        )
        goal["display_target"] = target

    return goals

def clean_up(user_id):
    today = date.today()
    goals = get_user_goals(user_id)

    clean = [
        goal["_id"]
        for goal in goals
        if goal.get("target_date")
        and today > date.fromisoformat(goal["target_date"])
    ]

    for goal_id in clean:
        delete_goal(user_id, goal_id)


def create_goal(user_id, goal_data):

    if validate_goal_data_type(goal_data):
        if validate_goal_rules(goal_data):

            goal_type = goal_data["goal_type"]

            if goal_type == "classes":
                goal_data["target_date"] = (
                    date.today() + timedelta(weeks=4)
                ).isoformat()

            elif goal_type == "weight":

                # Preserve starting weight for progress tracking
                goal_data["starting_weight"] = goal_data["current_weight"]

                duration = goal_data.pop("duration")

                goal_data["target_date"] = (
                    date.today() + timedelta(weeks=duration * 4)
                ).isoformat()

            elif goal_type == "pb":

                pb_type = goal_data["pb_type"]

                if pb_type in ["running", "rowing"]:
                    goal_data["pb_start_time"] = goal_data["pb_current_time"]

                elif pb_type == "bench_press":
                    goal_data["pb_start_weight"] = goal_data["pb_current_weight"]

                elif pb_type == "pull_ups":
                    goal_data["pb_start_reps"] = goal_data["pb_current_reps"]

            if insert_goal(user_id, goal_data):
                return True, "Success! Your Goal is ready to track"

            else:
                return False, (
                    f"Sorry, a goal for {goal_type} is already in progress. "
                    "Delete the goal to start a new journey"
                )

        else:
            return False, "Sorry, an invalid value has been given. Please try again."

    else:
        return False, "Sorry, an invalid data type has been given. Please try again."


# Advance Goal progress
def advance_goal(user_id, data):

    if not validate_advance_data_type(data):
        return False, "Invalid progress data type"

    if not validate_advance_rules(data):
        return False, "Invalid progress value"

    # Validate and convert MongoDB ObjectId
    try:
        goal_id = ObjectId(data["goal_id"])
    except (KeyError, InvalidId, TypeError):
        return False, "Invalid goal ID"

    goal_type = data["goal_type"]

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

    if result.matched_count == 0:
        return False, "Goal not found"

    return True, "Progress updated successfully"



def remove_goal(user_id, goal_id):
    try:
        ob_id = ObjectId(goal_id)
    except (InvalidId, TypeError):
        return False, "Invalid goal ID"

    result = delete_goal(user_id, ob_id)

    if result.deleted_count == 1:
        return True, "Goal deleted successfully"

    return False, "Goal not found"