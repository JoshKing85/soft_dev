from bson.int64 import Int64
from pymongo.errors import DuplicateKeyError, PyMongoError
from database.mongo_db import db



def create_profile(user_id, fitness_data, advertising_consent):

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
    db.profiles.delete_one({"user_id": Int64(user_id)})


def get_user_goals(user_id):
    return list(db.goals.find({"user_id": user_id}))

def delete_goal(user_id, goal_id):
    return db.goals.delete_one({
        "user_id": user_id,
        "_id": goal_id
    })

def insert_goal(user_id, goal_data):
    goal_data["user_id"] = user_id

    try:
        db.goals.insert_one(goal_data)
        return True

    except DuplicateKeyError:
        return False

    except PyMongoError as error:
        print(f"MongoDB insertion failed: {error}")
        return None

def update_goal(user_id, ob_id, field, current):
    return db.goals.update_one(
        {"user_id": user_id, "_id": ob_id},
        {"$set": {field: current}}
    )