import re
from decimal import Decimal, InvalidOperation
from datetime import timezone as dt_timezone

from django.db.models import Q
from rest_framework.exceptions import ValidationError

from .models import Device
from .serializers import StrictDateTimeField


ENUM_FILTERS = {
    "device_type": Device.DeviceType.values,
    "device_status": Device.DeviceStatus.values,
    "movement_status": Device.MovementStatus.values,
    "location_type": Device.LocationType.values,
}


BOOLEAN_FILTERS = {
    "is_online",
    "is_charging",
}


ALLOWED_ORDERING = {
    "device_name",
    "battery_percentage",
    "last_reported_at",
    "created_at",
}


ALLOWED_PARAMETERS = {
    "search",
    "device_type",
    "device_status",
    "is_online",
    "is_charging",
    "movement_status",
    "location_type",
    "battery_min",
    "battery_max",
    "temperature_min",
    "temperature_max",
    "reported_from",
    "reported_to",
    "ordering",
    "page",
    "page_size",
}


def invalid(field, message):
    raise ValidationError({
        field: [message]
    })


def parse_integer(field, value, minimum, maximum=None):

    if not re.fullmatch(r"[0-9]+", value):
        invalid(field, "Must be an integer.")

    try:
        number = int(value)
    except ValueError:
        invalid(field, "Invalid integer.")

    if number < minimum:
        invalid(
            field,
            f"Must be greater than or equal to {minimum}."
        )

    if maximum is not None and number > maximum:
        invalid(
            field,
            f"Must be less than or equal to {maximum}."
        )

    return number


def parse_decimal(field, value, minimum, maximum):

    if not re.fullmatch(
        r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)",
        value
    ):
        invalid(field, "Must be a valid number.")

    try:
        number = Decimal(value)

    except InvalidOperation:
        invalid(field, "Must be a valid number.")

    if not number.is_finite():
        invalid(field, "Must be a finite number.")

    if not minimum <= number <= maximum:
        invalid(
            field,
            f"Must be between {minimum} and {maximum}."
        )

    return number


def parse_timestamp(field, value):

    timestamp_field = StrictDateTimeField(
        default_timezone=dt_timezone.utc
    )

    try:
        return timestamp_field.run_validation(value)

    except ValidationError as exc:
        raise ValidationError({
            field: exc.detail
        })


def filter_devices(queryset, params):

    # Reject unknown or repeated query parameters

    for key in params.keys():

        if key not in ALLOWED_PARAMETERS:
            invalid(key, "Unknown query parameter.")

        if len(params.getlist(key)) != 1:
            invalid(
                key,
                "Repeated query parameters are not allowed."
            )

    # Search

    if "search" in params:

        search = params["search"].strip()

        if search:
            queryset = queryset.filter(
                Q(device_id__icontains=search)
                | Q(device_name__icontains=search)
                | Q(serial_number__icontains=search)
            )

    # Enum filters

    for field, allowed_values in ENUM_FILTERS.items():

        if field in params:

            value = params[field]

            if value not in allowed_values:
                invalid(
                    field,
                    f"Allowed values: {', '.join(allowed_values)}."
                )

            queryset = queryset.filter(
                **{field: value}
            )

    # Boolean filters

    for field in BOOLEAN_FILTERS:

        if field in params:

            value = params[field]

            if value not in ("true", "false"):
                invalid(
                    field,
                    "Must be lowercase true or false."
                )

            queryset = queryset.filter(
                **{field: value == "true"}
            )

    # Battery filters

    battery_min = None
    battery_max = None

    if "battery_min" in params:

        battery_min = parse_integer(
            "battery_min",
            params["battery_min"],
            0,
            100
        )

        queryset = queryset.filter(
            battery_percentage__gte=battery_min
        )

    if "battery_max" in params:

        battery_max = parse_integer(
            "battery_max",
            params["battery_max"],
            0,
            100
        )

        queryset = queryset.filter(
            battery_percentage__lte=battery_max
        )

    if (
        battery_min is not None
        and battery_max is not None
        and battery_min > battery_max
    ):
        invalid(
            "battery_min",
            "Must not exceed battery_max."
        )

    # Temperature filters

    temperature_min = None
    temperature_max = None

    if "temperature_min" in params:

        temperature_min = parse_decimal(
            "temperature_min",
            params["temperature_min"],
            Decimal("-80"),
            Decimal("100")
        )

        queryset = queryset.filter(
            temperature__gte=temperature_min
        )

    if "temperature_max" in params:

        temperature_max = parse_decimal(
            "temperature_max",
            params["temperature_max"],
            Decimal("-80"),
            Decimal("100")
        )

        queryset = queryset.filter(
            temperature__lte=temperature_max
        )

    if (
        temperature_min is not None
        and temperature_max is not None
        and temperature_min > temperature_max
    ):
        invalid(
            "temperature_min",
            "Must not exceed temperature_max."
        )

    # Reported timestamp filters

    reported_from = None
    reported_to = None

    if "reported_from" in params:

        reported_from = parse_timestamp(
            "reported_from",
            params["reported_from"]
        )

        queryset = queryset.filter(
            last_reported_at__gte=reported_from
        )

    if "reported_to" in params:

        reported_to = parse_timestamp(
            "reported_to",
            params["reported_to"]
        )

        queryset = queryset.filter(
            last_reported_at__lte=reported_to
        )

    if (
        reported_from is not None
        and reported_to is not None
        and reported_from > reported_to
    ):
        invalid(
            "reported_from",
            "Must not be later than reported_to."
        )

    # Ordering

    ordering = params.get(
        "ordering",
        "-created_at"
    )

    ordering_field = (
        ordering[1:]
        if ordering.startswith("-")
        else ordering
    )

    if ordering_field not in ALLOWED_ORDERING:
        invalid(
            "ordering",
            "Unsupported ordering field."
        )

    queryset = queryset.order_by(
        ordering,
        "id"
    )

    # Pagination parameters

    page = parse_integer(
        "page",
        params.get("page", "1"),
        1
    )

    page_size = parse_integer(
        "page_size",
        params.get("page_size", "10"),
        1,
        100
    )

    return queryset, page, page_size