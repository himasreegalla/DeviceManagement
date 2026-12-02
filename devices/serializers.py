import re
from decimal import Decimal
from datetime import timezone as dt_timezone

from rest_framework import serializers

from .models import Device
from .validators import (
    IMMUTABLE_FIELDS,
    SERVER_FIELDS,
    validate_device_id,
    validate_serial_number,
    validate_imei,
    validate_iccid,
    validate_model_number,
    validate_hardware_version,
    validate_firmware_version,
    validate_contact_phone,
    validate_not_future_date,
    validate_not_future_datetime,
    validate_device_state,
)


# ==========================================
# STRICT FIELD TYPES
# ==========================================

class StrictStringMixin:

    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError(
                "Must be a JSON string."
            )

        return super().to_internal_value(data.strip())


class StrictCharField(
    StrictStringMixin,
    serializers.CharField
):
    pass


class StrictEmailField(
    StrictStringMixin,
    serializers.EmailField
):
    pass


class StrictChoiceField(
    StrictStringMixin,
    serializers.ChoiceField
):
    pass


class StrictIntegerField(serializers.IntegerField):

    def to_internal_value(self, data):
        if type(data) is not int:
            raise serializers.ValidationError(
                "Must be a JSON integer."
            )

        return super().to_internal_value(data)


class StrictBooleanField(serializers.BooleanField):

    def to_internal_value(self, data):
        if type(data) is not bool:
            raise serializers.ValidationError(
                "Must be a JSON boolean: true or false."
            )

        return super().to_internal_value(data)


class StrictDecimalField(serializers.DecimalField):

    def to_internal_value(self, data):
        if type(data) not in (int, float, Decimal):
            raise serializers.ValidationError(
                "Must be a JSON number."
            )

        return super().to_internal_value(data)


class StrictDateField(serializers.DateField):

    def to_internal_value(self, data):
        if (
            not isinstance(data, str)
            or not re.fullmatch(
                r"[0-9]{4}-[0-9]{2}-[0-9]{2}",
                data.strip()
            )
        ):
            raise serializers.ValidationError(
                "Date must follow YYYY-MM-DD format."
            )

        return super().to_internal_value(data.strip())


class StrictDateTimeField(serializers.DateTimeField):

    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError(
                "Must be an ISO 8601 timestamp."
            )

        data = data.strip()

        if (
            "T" not in data
            or not re.search(
                r"(Z|[+-][0-9]{2}:?[0-9]{2})$",
                data
            )
        ):
            raise serializers.ValidationError(
                "Timestamp must include timezone information."
            )

        return super().to_internal_value(data)


# ==========================================
# CLIENT FIELD NAMES
# ==========================================

CLIENT_FIELDS = (
    "device_id",
    "device_name",
    "device_type",
    "serial_number",
    "imei",
    "iccid",
    "manufacturer",
    "model_number",
    "hardware_version",
    "firmware_version",
    "battery_percentage",
    "signal_strength",
    "temperature",
    "humidity",
    "latitude",
    "longitude",
    "location_type",
    "power_source",
    "is_charging",
    "is_online",
    "movement_status",
    "device_status",
    "sampling_interval",
    "upload_interval",
    "last_reported_at",
    "manufactured_on",
    "registered_on",
    "contact_email",
    "contact_phone",
    "description",
)


# ==========================================
# DEVICE SERIALIZER
# ==========================================

class DeviceSerializer(serializers.ModelSerializer):

    device_id = StrictCharField(
        max_length=30,
        validators=[validate_device_id]
    )

    device_name = StrictCharField(
        min_length=3,
        max_length=100
    )

    device_type = StrictChoiceField(
        choices=Device.DeviceType.choices
    )

    serial_number = StrictCharField(
        max_length=30,
        validators=[validate_serial_number]
    )

    imei = StrictCharField(
        max_length=15,
        validators=[validate_imei]
    )

    iccid = StrictCharField(
        max_length=20,
        validators=[validate_iccid]
    )

    manufacturer = StrictCharField(
        min_length=2,
        max_length=80
    )

    model_number = StrictCharField(
        min_length=2,
        max_length=40,
        validators=[validate_model_number]
    )

    hardware_version = StrictCharField(
        max_length=20,
        validators=[validate_hardware_version]
    )

    firmware_version = StrictCharField(
        max_length=20,
        validators=[validate_firmware_version]
    )

    battery_percentage = StrictIntegerField(
        min_value=0,
        max_value=100
    )

    signal_strength = StrictIntegerField(
        min_value=-120,
        max_value=0
    )

    temperature = StrictDecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("-80"),
        max_value=Decimal("100"),
        coerce_to_string=False
    )

    humidity = StrictDecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=Decimal("0"),
        max_value=Decimal("100"),
        coerce_to_string=False
    )

    latitude = StrictDecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=Decimal("-90"),
        max_value=Decimal("90"),
        coerce_to_string=False
    )

    longitude = StrictDecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=Decimal("-180"),
        max_value=Decimal("180"),
        coerce_to_string=False
    )

    location_type = StrictChoiceField(
        choices=Device.LocationType.choices
    )

    power_source = StrictChoiceField(
        choices=Device.PowerSource.choices
    )

    is_charging = StrictBooleanField()

    is_online = StrictBooleanField()

    movement_status = StrictChoiceField(
        choices=Device.MovementStatus.choices
    )

    device_status = StrictChoiceField(
        choices=Device.DeviceStatus.choices
    )

    sampling_interval = StrictIntegerField(
        min_value=1,
        max_value=1440
    )

    upload_interval = StrictIntegerField(
        min_value=1,
        max_value=1440
    )

    last_reported_at = StrictDateTimeField(
        default_timezone=dt_timezone.utc,
        validators=[validate_not_future_datetime]
    )

    manufactured_on = StrictDateField(
        validators=[validate_not_future_date]
    )

    registered_on = StrictDateField(
        validators=[validate_not_future_date]
    )

    contact_email = StrictEmailField(
        max_length=254
    )

    contact_phone = StrictCharField(
        max_length=16,
        validators=[validate_contact_phone]
    )

    description = StrictCharField(
        max_length=500,
        allow_blank=True,
        required=True
    )

    class Meta:
        model = Device

        fields = (
            "id",
            *CLIENT_FIELDS,
            "created_at",
            "updated_at",
            "is_deleted",
            "deleted_at",
        )

        read_only_fields = (
            "id",
            "created_at",
            "updated_at",
            "is_deleted",
            "deleted_at",
        )

        validators = []

    # ======================================
    # UPDATE FIELD REQUIREMENTS
    # ======================================

    def get_fields(self):
        fields = super().get_fields()

        if self.instance is not None:
            for field_name in IMMUTABLE_FIELDS:
                fields[field_name].required = False

        return fields

    # ======================================
    # REJECT UNKNOWN AND READ-ONLY FIELDS
    # ======================================

    def to_internal_value(self, data):

        if not isinstance(data, dict):
            raise serializers.ValidationError({
                "non_field_errors": [
                    "Request body must be a JSON object."
                ]
            })

        if self.partial and not data:
            raise serializers.ValidationError({
                "non_field_errors": [
                    "PATCH requires at least one mutable field."
                ]
            })

        errors = {}

        for field_name in data:

            if field_name in SERVER_FIELDS:
                errors[field_name] = [
                    "This field is read-only."
                ]

            elif (
                self.instance is not None
                and field_name in IMMUTABLE_FIELDS
            ):
                errors[field_name] = [
                    "This field is immutable."
                ]

            elif field_name not in CLIENT_FIELDS:
                errors[field_name] = [
                    "Unknown field."
                ]

        if errors:
            raise serializers.ValidationError(errors)

        return super().to_internal_value(data)

    # ======================================
    # CROSS-FIELD VALIDATION
    # ======================================

    def validate(self, attrs):

        if self.instance is None:
            merged_data = dict(attrs)

        else:
            merged_data = {
                field: getattr(self.instance, field)
                for field in CLIENT_FIELDS
            }

            merged_data.update(attrs)

        validate_device_state(
            merged_data,
            creating=self.instance is None
        )

        return attrs