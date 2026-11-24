# Validate goal dict data
def validate_goal_data_type(goal_data):
     
    GOALS_SCHEMAS = {
        
        "classes" : {
            "activity_target": int
        },

        "weight": {
            "current_weight": float,
            "target_weight": float,
            "weight_unit": str,
            "duration": int
        },

        "pb":{

            "pb_type": str
        }
    }
     
    PB_SCHEMAS = {
        "running": {
            "pb_current_time": str,
        },

        "rowing": {
            "pb_current_time": str,
        },

        "bench_press": {
            "pb_current_weight": float,
        },

        "pull_ups": {
            "pb_current_reps": int,
        }
    }

    goal_type = goal_data.get("goal_type")
    schema = GOALS_SCHEMAS.get(goal_type)
    
    if schema is None:
        return False

    if goal_type == "pb":
        activity = goal_data.get("pb_type")
        pb_schema = PB_SCHEMAS.get(activity)

        if pb_schema is None:
            return False

        schema = {**schema, **pb_schema}

    for field, expected_type in schema.items():
        try:
            goal_data[field] = expected_type(goal_data[field])

        except (KeyError, ValueError, TypeError):
            return False

    return True

# validate that goal data is within business rules.
def validate_goal_rules(goal_data):

    goal_type = goal_data["goal_type"]

    match goal_type:

        # CLASSES
        case "classes":
            target = goal_data["activity_target"]

            if target not in (10, 15, 20):
                return False

            return True

        # WEIGHT
        case "weight":
            unit = goal_data["weight_unit"]

            if unit not in ("kg", "st"):
                return False

            current_weight = goal_data["current_weight"]
            target_weight = goal_data["target_weight"]
            duration = goal_data["duration"]

            # Validate permitted duration
            if duration not in (3, 6, 9, 12):
                return False

            # Validate weight boundaries
            if unit == "kg":
                if not 30 <= current_weight <= 250:
                    return False

                if not 30 <= target_weight <= 250:
                    return False

            elif unit == "st":
                if not 4.72 <= current_weight <= 39.37:
                    return False

                if not 4.72 <= target_weight <= 39.37:
                    return False

            return True

        # PERSONAL BEST
        case "pb":
            activity = goal_data["pb_type"]

            match activity:

                # RUNNING / ROWING
                case "running" | "rowing":
                    time_value = goal_data["pb_current_time"]

                    try:
                        hours, minutes, seconds = map(
                            int, time_value.split(":")
                        )
                    except (ValueError, TypeError):
                        return False

                    # Validate time format
                    if not (0 <= minutes < 60 and 0 <= seconds < 60):
                        return False

                    total_seconds = (
                        hours * 3600
                        + minutes * 60
                        + seconds
                    )

                    # Provisional boundary: 1 second to 24 hours
                    if not 1 <= total_seconds <= 86400:
                        return False

                # BENCH PRESS
                case "bench_press":
                    weight = goal_data["pb_current_weight"]

                    # Provisional record-based upper limit
                    if not 0 < weight <= 372.75:
                        return False

                # PULL-UPS
                case "pull_ups":
                    reps = goal_data["pb_current_reps"]

                    # Provisional upper limit
                    if not 1 <= reps <= 150:
                        return False

                case _:
                    return False

            return True

        # INVALID GOAL TYPE
        case _:
            return False
        


def validate_advance_data_type(data):
    try:
        goal_type = data["goal_type"]

        if goal_type == "classes":
            data["classes_progress"] = int(data["classes_progress"])

        elif goal_type == "weight":
            data["current_weight"] = float(data["current_weight"])

        elif goal_type == "pb":
            pb_type = data["pb_type"]

            if pb_type in ["running", "rowing"]:
                time = data["pb_current_time"]
                parts = time.split(":")

                if len(parts) != 3:
                    return False

                hours, minutes, seconds = map(int, parts)

                if not (0 <= minutes < 60 and 0 <= seconds < 60):
                    return False

            elif pb_type == "bench_press":
                data["pb_current_weight"] = float(data["pb_current_weight"])

            elif pb_type == "pull_ups":
                data["pb_current_reps"] = int(data["pb_current_reps"])

            else:
                return False

        else:
            return False

        return True

    except (KeyError, ValueError, TypeError, OverflowError):
        return False


def validate_advance_rules(data):
    goal_type = data["goal_type"]

    if goal_type == "classes":
        return data["classes_progress"] >= 0

    elif goal_type == "weight":
        return data["current_weight"] > 0

    elif goal_type == "pb":
        pb_type = data["pb_type"]

        if pb_type in ["running", "rowing"]:
            hours, minutes, seconds = map(
                int, data["pb_current_time"].split(":")
            )
            return hours * 3600 + minutes * 60 + seconds > 0

        elif pb_type == "bench_press":
            return data["pb_current_weight"] > 0

        elif pb_type == "pull_ups":
            return data["pb_current_reps"] >= 1

    return False

