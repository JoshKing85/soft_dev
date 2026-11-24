from bson.int64 import Int64
from pymongo.errors import (
    DuplicateKeyError,
    PyMongoError,
    AutoReconnect
)
from database.mongo_db import db
from src.schemas.goals_schema import (
    validate_stored_goal_data_type,
    validate_stored_goal_rules
)


def create_profile(user_id, fitness_data, advertising_consent):
    """Create a member profile and return its MongoDB document ID."""

    profile = {
        "user_id": Int64(user_id),
        "fitness": {
            "exercise_types": fitness_data.get("exercise_types", []),
            "classes": fitness_data.get("classes", []),
            "preferred_time": fitness_data.get("preferred_time", "")
        },
        "advertising_consent": bool(advertising_consent)
    }

    result = db.profiles.insert_one(profile)

    return result.inserted_id


def delete_profile(user_id):
    """Delete a member profile by user ID."""

    db.profiles.delete_one({"user_id": Int64(user_id)})

def get_user_goals(user_id):
    """Retrieve and validate stored goals before returning them."""

    goals = list(db.goals.find({"user_id": user_id}))

    for goal in goals:

        if not validate_stored_goal_data_type(goal):
            raise ValueError("Invalid stored goal data type")

        if not validate_stored_goal_rules(goal):
            raise ValueError("Invalid stored goal value")

    return goals

def insert_goal(user_id, goal_data):
    """Insert a goal and return True for success, False for duplication
    or None for other MongoDB insertion failures."""

    goal_data["user_id"] = user_id

    try:
        db.goals.insert_one(goal_data)
        return True

    except AutoReconnect:
        raise

    except DuplicateKeyError:
        return False

    except PyMongoError as error:
        print(f"MongoDB insertion failed: {error}")
        return None


def update_goal(user_id, ob_id, field, current):
    """Update a goal belonging to the specified user and return the update result."""

    return db.goals.update_one(
        {"user_id": user_id, "_id": ob_id},
        {"$set": {field: current}}
    )


def delete_goal(user_id, goal_id):
    """Delete a goal belonging to the specified user and return the deletion result."""

    return db.goals.delete_one({
        "user_id": user_id,
        "_id": goal_id
    })