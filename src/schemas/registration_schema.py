import re
from datetime import date
from pydantic import BaseModel, ValidationError


class UserDetailsSchema(BaseModel):
    """Define required fields and data types for user registration."""

    first_name: str
    last_name: str
    email: str
    confirm_email: str
    phone_number: str
    address: str
    date_of_birth: str
    gender: str
    password: str
    confirm_password: str


def validate_user_data_type(form):
    """Validate user details and return a boolean indicating validity."""

    try:
        validated = UserDetailsSchema.model_validate(form)

        # Preserve the existing dictionary-based interface.
        form.update(validated.model_dump())

        return True

    except ValidationError:
        return False


def validate_user_rules(form):
    """Validate registration rules and return validity and error message."""

    # Ensure all required fields contain a value.
    if any(not value.strip() for value in form.values()):
        return False, "Please complete all required fields."

    email = form["email"].strip()
    confirm_email = form["confirm_email"].strip()

    # Validate email format.
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Please enter a valid email address."

    # Verify matching email addresses and passwords.
    if email != confirm_email:
        return False, "Email addresses do not match."

    if form["password"] != form["confirm_password"]:
        return False, "Passwords do not match."

    # Validate UK phone number format.
    phone = form["phone_number"]

    if not (phone.isdigit() and phone.startswith("0") and len(phone) == 11):
        return False, "Please enter a valid 11-digit phone number."

    # Validate date-of-birth format.
    try:
        dob = date.fromisoformat(form["date_of_birth"])

    except ValueError:
        return False, "Please enter a valid date of birth."

    # Calculate age, accounting for whether the birthday has passed.
    today = date.today()

    age = today.year - dob.year - (
        (today.month, today.day) < (dob.month, dob.day)
    )

    if not 18 <= age <= 120:
        return False, "Please enter a valid date of birth."

    # Validate permitted gender values.
    if form["gender"] not in (
        "male", "female", "other", "prefer_not_to_say"
    ):
        return False, "Please select a valid gender."

    return True, None