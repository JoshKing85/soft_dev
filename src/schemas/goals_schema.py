from pydantic import BaseModel, ValidationError, field_validator, ConfigDict
from typing import Literal
from datetime import date
from bson import ObjectId
from math import isfinite


# Goal creation schemas

class ClassesGoalSchema(BaseModel):
    """Define required fields and data types for class attendance goals."""

    goal_type: Literal["classes"]
    activity_target: int


class WeightGoalSchema(BaseModel):
    """Define required fields and data types for weight goals."""

    goal_type: Literal["weight"]
    current_weight: float
    target_weight: float
    weight_unit: Literal["kg", "st"]
    duration: int


# Personal best schemas shared between creation and advancement

class TimePBSchema(BaseModel):
    """Define required fields and validate time-based personal best goals."""

    goal_type: Literal["pb"]
    pb_type: Literal["running", "rowing"]
    pb_current_time: str

    @field_validator("pb_current_time")
    @classmethod
    def validate_time(cls, value):
        """Validate the time format and component values."""

        try:
            hours, minutes, seconds = map(int, value.split(":"))

        except ValueError:
            raise ValueError("Invalid time format")

        if not (hours >= 0 and 0 <= minutes < 60 and 0 <= seconds < 60):
            raise ValueError("Invalid time values")

        return value


class BenchPressPBSchema(BaseModel):
    """Define required fields and data types for bench press goals."""

    goal_type: Literal["pb"]
    pb_type: Literal["bench_press"]
    pb_current_weight: float


class PullUpsPBSchema(BaseModel):
    """Define required fields and data types for pull-up goals."""

    goal_type: Literal["pb"]
    pb_type: Literal["pull_ups"]
    pb_current_reps: int


# Goal advancement schemas

class ClassesAdvanceSchema(BaseModel):
    """Define required fields for updating class attendance progress."""

    goal_type: Literal["classes"]
    classes_progress: int


class WeightAdvanceSchema(BaseModel):
    """Define required fields for updating weight progress."""

    goal_type: Literal["weight"]
    current_weight: float
    weight_unit: Literal["kg", "st"]


# Stored goal schemas

class StoredClassesGoalSchema(BaseModel):
    """Define stored fields required for class goal presentation."""

    model_config = ConfigDict(strict=True)

    goal_type: Literal["classes"]
    activity_target: int
    classes_progress: int = 0
    target_date: str


class StoredWeightGoalSchema(BaseModel):
    """Define stored fields required for weight goal presentation."""

    model_config = ConfigDict(strict=True)

    goal_type: Literal["weight"]
    starting_weight: float
    current_weight: float
    target_weight: float
    weight_unit: Literal["kg", "st"]
    target_date: str


class StoredTimePBSchema(BaseModel):
    """Define stored fields required for time-based goal presentation."""

    model_config = ConfigDict(strict=True)

    goal_type: Literal["pb"]
    pb_type: Literal["running", "rowing"]
    pb_start_time: str
    pb_current_time: str


class StoredBenchPressPBSchema(BaseModel):
    """Define stored fields required for bench press goal presentation."""

    model_config = ConfigDict(strict=True)

    goal_type: Literal["pb"]
    pb_type: Literal["bench_press"]
    pb_start_weight: float
    pb_current_weight: float


class StoredPullUpsPBSchema(BaseModel):
    """Define stored fields required for pull-up goal presentation."""

    model_config = ConfigDict(strict=True)

    goal_type: Literal["pb"]
    pb_type: Literal["pull_ups"]
    pb_start_reps: int
    pb_current_reps: int


# Schema mappings

PB_SCHEMAS = {
    "running": TimePBSchema,
    "rowing": TimePBSchema,
    "bench_press": BenchPressPBSchema,
    "pull_ups": PullUpsPBSchema
}

GOAL_SCHEMAS = {
    "classes": ClassesGoalSchema,
    "weight": WeightGoalSchema
}

ADVANCE_SCHEMAS = {
    "classes": ClassesAdvanceSchema,
    "weight": WeightAdvanceSchema
}

STORED_GOAL_SCHEMAS = {
    "classes": StoredClassesGoalSchema,
    "weight": StoredWeightGoalSchema
}

STORED_PB_SCHEMAS = {
    "running": StoredTimePBSchema,
    "rowing": StoredTimePBSchema,
    "bench_press": StoredBenchPressPBSchema,
    "pull_ups": StoredPullUpsPBSchema
}


# Shared schema validation

def _validate_schema(data, schemas, pb_schemas=PB_SCHEMAS):
    """Select a schema, validate field types and return validity."""

    goal_type = data.get("goal_type")

    if not isinstance(goal_type, str):
        return False

    if goal_type == "pb":

        pb_type = data.get("pb_type")

        if not isinstance(pb_type, str):
            return False

        schema = pb_schemas.get(pb_type)

    else:
        schema = schemas.get(goal_type)

    if schema is None:
        return False

    try:
        validated = schema.model_validate(data)

        # Update validated fields while preserving additional dictionary fields.
        data.update(validated.model_dump())

        return True

    except ValidationError:
        return False


# Goal creation validation

def validate_goal_data_type(goal_data):
    """Validate and convert goal creation data and return validity."""

    return _validate_schema(goal_data, GOAL_SCHEMAS)


def validate_goal_rules(goal_data):
    """Validate goal creation data against business rules and return validity."""

    goal_type = goal_data["goal_type"]

    match goal_type:

        case "classes":

            target = goal_data["activity_target"]

            return target in (10, 15, 20)

        case "weight":

            unit = goal_data["weight_unit"]
            current_weight = goal_data["current_weight"]
            target_weight = goal_data["target_weight"]
            duration = goal_data["duration"]

            if unit not in ("kg", "st"):
                return False

            if duration not in (3, 6, 9, 12):
                return False

            # Weight boundaries depend on the selected unit.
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

        case "pb":

            activity = goal_data["pb_type"]

            match activity:

                case "running" | "rowing":

                    hours, minutes, seconds = map(
                        int, goal_data["pb_current_time"].split(":")
                    )

                    total_seconds = (
                        hours * 3600
                        + minutes * 60
                        + seconds
                    )

                    # Provisional boundary of one second to 24 hours.
                    return 1 <= total_seconds <= 86400

                case "bench_press":

                    weight = goal_data["pb_current_weight"]

                    # Provisional record-based upper limit.
                    return 0 < weight <= 372.75

                case "pull_ups":

                    reps = goal_data["pb_current_reps"]

                    # Provisional upper limit.
                    return 1 <= reps <= 150

                case _:
                    return False

        case _:
            return False


# Goal advancement validation

def validate_advance_data_type(data):
    """Validate and convert goal advancement data and return validity."""

    return _validate_schema(data, ADVANCE_SCHEMAS)


def validate_advance_rules(data):
    """Validate goal advancement data against business rules and return validity."""

    goal_type = data["goal_type"]

    match goal_type:

        case "classes":

            return data["classes_progress"] >= 0

        case "weight":

            unit = data["weight_unit"]
            current_weight = data["current_weight"]

            if unit == "kg":
                return 30 <= current_weight <= 250

            elif unit == "st":
                return 4.72 <= current_weight <= 39.37

            return False

        case "pb":

            # Personal best creation and advancement share identical rules.
            return validate_goal_rules(data)

        case _:
            return False


# Stored goal validation

def validate_stored_goal_data_type(data):
    """Validate fields required for current goal model construction."""

    if not isinstance(data.get("_id"), ObjectId):
        return False

    return _validate_schema(
        data,
        STORED_GOAL_SCHEMAS,
        STORED_PB_SCHEMAS
    )


def validate_stored_goal_rules(data):
    """Validate stored values required for calculations and presentation."""

    goal_type = data["goal_type"]

    # Ensure stored deadlines can be parsed during goal cleanup.
    if data.get("target_date") is not None:

        try:
            date.fromisoformat(data["target_date"])

        except (ValueError, TypeError):
            return False

    match goal_type:

        case "classes":

            return (
                data["activity_target"] > 0
                and data["classes_progress"] >= 0
            )

        case "weight":

            # Ensure weight values are finite and positive.
            for field in (
                "starting_weight",
                "current_weight",
                "target_weight"
            ):

                if not isfinite(data[field]) or data[field] <= 0:
                    return False

            return True

        case "pb":

            match data["pb_type"]:

                case "running" | "rowing":

                    # Ensure both times can be converted into seconds.
                    for field in ("pb_start_time", "pb_current_time"):

                        try:
                            hours, minutes, seconds = map(
                                int, data[field].split(":")
                            )

                        except ValueError:
                            return False

                        if not (
                            hours >= 0
                            and 0 <= minutes < 60
                            and 0 <= seconds < 60
                        ):
                            return False

                        total_seconds = (
                            hours * 3600
                            + minutes * 60
                            + seconds
                        )

                        if total_seconds <= 0:
                            return False

                    return True

                case "bench_press":

                    for field in (
                        "pb_start_weight",
                        "pb_current_weight"
                    ):

                        if not isfinite(data[field]) or data[field] <= 0:
                            return False

                    return True

                case "pull_ups":

                    return (
                        data["pb_start_reps"] > 0
                        and data["pb_current_reps"] > 0
                    )

                case _:
                    return False

        case _:
            return False