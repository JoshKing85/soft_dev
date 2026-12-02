
import re

from werkzeug.security import generate_password_hash

from database.postgres_db import get_connection
from datetime import datetime, timezone

from src.repositories.postgres_repo import (
    create_user,
    email_exists,
    add_membership,
    membership_exists
)

from src.repositories.mongodb_repo import (
    create_profile,
    delete_profile
)


def register_user(user_data, connection):
    '''  Hash password and register user: 
    Return the registration outcome, including the user ID or error.'''

    # Check for existing email
    if email_exists(user_data["email"], connection):
        return {
            "success": False,
            "error": "Email address already registered"
        }

    user_id = create_user(user_data, connection)

    return {
        "success": True,
        "user_id": user_id
    }



def register_membership(memb_data, connection):
    '''Register membership if unique: 
    Return the registration outcome, including the user ID or error.'''

    # Check for existing membership
    if membership_exists(memb_data["user_id"], connection):
        return {
            "success": False,
            "error": "User already has an active membership"
        }

    user_id = add_membership(memb_data, connection)

    return {
        "success": True,
        "user_id": user_id
    }


def registration(registration_data):
    """Register and persist user details across PostgreSQL and MongoDB.
    Roll back uncommitted PostgreSQL changes if an exception occurs.
    Only committ postgres if mongo db creation succeeds.
    If MongoDB insertion succeeds but PostgreSQL fails, attempt to delete
    the MongoDB profile as a compensating operation.
    Return the registration outcome, including the user ID or error."""

    plan_ids = {
        "standard": 1,
        "plus": 2,
        "premium": 3
    }

    plan = registration_data["membership"]["plan"]

    if plan not in plan_ids:
        return {
            "success": False,
            "step": 2,
            "error": "Invalid membership plan selected."
        }

    user_id = None
    mongo_created = False

    try:
        # PostgreSQL transaction remains open
        # until MongoDB profile creation succeeds.
        with get_connection() as connection:

            # 1. Create PostgreSQL user
            user_result = register_user(
                registration_data["user_data"],
                connection
            )

            if not user_result["success"]:
                return {
                    "success": False,
                    "step": 1,
                    "error": user_result["error"]
                }

            user_id = user_result["user_id"]

            # 2. Create PostgreSQL membership
            membership_result = register_membership(
                {
                    "user_id": user_id,
                    "memp_id": plan_ids[plan]
                },
                connection
            )

            if not membership_result["success"]:
                connection.rollback()

                return {
                    "success": False,
                    "step": 2,
                    "error": membership_result["error"]
                }

            # 3. Create MongoDB profile
            create_profile(
                user_id=user_id,
                fitness_data=registration_data["fitness"],
                advertising_consent=registration_data.get(
                    "advertising_consent", False
                )
            )

            mongo_created = True

            # 4. Commit PostgreSQL only after
            # MongoDB profile creation succeeds.
            connection.commit()

        return {
            "success": True,
            "step": None,
            "user_id": user_id
        }

    except Exception:
        if mongo_created:
            try:
                delete_profile(user_id)

            except Exception as e:
                print(f"MongoDB profile clean up failed for user {user_id}: {e}")

        raise


def validate_verification_code(registration_data, code):
    """Validate the verification code, expiry and permitted attempts."""

    verification_data = registration_data.get("email_verification", {})

    if not verification_data:
        return "missing"

    if datetime.now(timezone.utc) >= verification_data["expires_at"]:
        return "expired"

    if verification_data["attempts"] >= 3:
        return "locked"

    if verification_data.get("code") == code:
        return "verified"

    return "invalid"
    