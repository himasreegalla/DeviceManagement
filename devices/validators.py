import re
from datetime import timezone as dt_timezone

from django.utils import timezone
from rest_framework import serializers


IMMUTABLE_FIELDS = {
    "device_id",
    "serial_number",
    "imei",
}

SERVER_FIELDS = {
    "id",
    "created_at",
    "updated_at",
    "is_deleted",
    "deleted_at",
}


def validate_device_id(value):
    if not re.fullmatch(r"MOCK-[A-Z0-9]{6,20}", value):
        raise serializers.ValidationError(
            "Device ID must match MOCK-[A-Z0-9]{6,20}."
        )
    return value


def validate_serial_number(value):
    if not re.fullmatch(r"[A-Z0-9]{8,30}", value):
        raise serializers.ValidationError(
            "Serial number must contain 8–30 uppercase "
            "letters or digits."
        )
    return value


def validate_imei(value):
    if not re.fullmatch(r"[0-9]{15}", value):
        raise serializers.ValidationError(
            "IMEI must contain exactly 15 ASCII digits."
        )

    total = 0

    for index, character in enumerate(reversed(value)):
        digit = int(character)

        if index % 2 == 1:
            digit *= 2

            if digit > 9:
                digit -= 9

        total += digit

    if total % 10 != 0:
        raise serializers.ValidationError(
            "IMEI has an invalid Luhn checksum."
        )

    return value


def validate_iccid(value):
    if not re.fullmatch(r"[0-9]{19,20}", value):
        raise serializers.ValidationError(
            "ICCID must contain 19 or 20 ASCII digits."
        )
    return value


def validate_model_number(value):
    if not re.fullmatch(r"[A-Za-z0-9_-]{2,40}", value):
        raise serializers.ValidationError(
            "Model number must contain 2–40 letters, "
            "digits, hyphens or underscores."
        )
    return value


def validate_hardware_version(value):
    if not re.fullmatch(r"[0-9]+\.[0-9]+(\.[0-9]+)?", value):
        raise serializers.ValidationError(
            "Hardware version must follow X.Y or X.Y.Z."
        )
    return value


def validate_firmware_version(value):
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
        raise serializers.ValidationError(
            "Firmware version must follow X.Y.Z."
        )
    return value


def validate_contact_phone(value):
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", value):
        raise serializers.ValidationError(
            "Phone number must follow E.164 format."
        )
    return value


def validate_not_future_date(value):
    today = timezone.now().astimezone(
        dt_timezone.utc
    ).date()

    if value > today:
        raise serializers.ValidationError(
            "Date cannot be in the future."
        )

    return value


def validate_not_future_datetime(value):
    if timezone.is_naive(value):
        raise serializers.ValidationError(
            "Timestamp must contain timezone information."
        )

    value = value.astimezone(dt_timezone.utc)

    if value > timezone.now():
        raise serializers.ValidationError(
            "Timestamp cannot be in the future."
        )

    return value


def validate_device_state(data, creating=False):
    errors = {}

    def add_error(field, message):
        errors.setdefault(field, []).append(message)

    sampling = data["sampling_interval"]
    upload = data["upload_interval"]

    if upload < sampling:
        add_error(
            "upload_interval",
            "Must be greater than or equal to sampling_interval."
        )

    if sampling > 0 and upload % sampling != 0:
        add_error(
            "upload_interval",
            "Must be a multiple of sampling_interval."
        )

    if (
        data["is_charging"]
        and data["power_source"] != "EXTERNAL"
    ):
        add_error(
            "is_charging",
            "Charging is allowed only with EXTERNAL power."
        )

    manufactured = data["manufactured_on"]
    registered = data["registered_on"]

    reported_date = data["last_reported_at"].astimezone(
        dt_timezone.utc
    ).date()

    if manufactured > registered:
        add_error(
            "manufactured_on",
            "Must be on or before registered_on."
        )

    if registered > reported_date:
        add_error(
            "registered_on",
            "Must be on or before the UTC date of last_reported_at."
        )

    if creating and data["device_status"] == "IN_TRIP":
        add_error(
            "device_status",
            "New devices must be AVAILABLE or MAINTENANCE."
        )

    if errors:
        raise serializers.ValidationError(errors)

    return data