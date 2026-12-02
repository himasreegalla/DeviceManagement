import uuid

from django.db import models
from django.db.models import Q, F, Value, Func
from django.db.models.functions import Mod, NullIf
from django.db.models.lookups import Exact


class Device(models.Model):

    # ==========================================
    # ENUM CHOICES
    # ==========================================

    class DeviceType(models.TextChoices):
        TF6 = "TF6", "TF6"
        TF6S = "TF6S", "TF6S"

    class LocationType(models.TextChoices):
        GPS = "GPS", "GPS"
        WIFI = "WIFI", "WiFi"
        CELL = "CELL", "Cell"

    class PowerSource(models.TextChoices):
        BATTERY = "BATTERY", "Battery"
        EXTERNAL = "EXTERNAL", "External"

    class MovementStatus(models.TextChoices):
        MOVING = "MOVING", "Moving"
        IDLE = "IDLE", "Idle"

    class DeviceStatus(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        IN_TRIP = "IN_TRIP", "In Trip"
        MAINTENANCE = "MAINTENANCE", "Maintenance"

    # ==========================================
    # PRIMARY KEY
    # ==========================================

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    # ==========================================
    # DEVICE IDENTIFICATION
    # ==========================================

    device_id = models.CharField(
        max_length=30,
        unique=True
    )

    device_name = models.CharField(
        max_length=100
    )

    device_type = models.CharField(
        max_length=10,
        choices=DeviceType.choices
    )

    serial_number = models.CharField(
        max_length=30,
        unique=True
    )

    imei = models.CharField(
        max_length=15,
        unique=True
    )

    iccid = models.CharField(
        max_length=20,
        unique=True
    )

    # ==========================================
    # MANUFACTURER INFORMATION
    # ==========================================

    manufacturer = models.CharField(
        max_length=80
    )

    model_number = models.CharField(
        max_length=40
    )

    hardware_version = models.CharField(
        max_length=20
    )

    firmware_version = models.CharField(
        max_length=20
    )

    # ==========================================
    # SENSOR INFORMATION
    # ==========================================

    battery_percentage = models.SmallIntegerField()

    signal_strength = models.SmallIntegerField()

    temperature = models.DecimalField(
        max_digits=5,
        decimal_places=2
    )

    humidity = models.DecimalField(
        max_digits=5,
        decimal_places=2
    )

    # ==========================================
    # LOCATION INFORMATION
    # ==========================================

    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6
    )

    location_type = models.CharField(
        max_length=10,
        choices=LocationType.choices
    )

    # ==========================================
    # POWER AND OPERATIONAL STATUS
    # ==========================================

    power_source = models.CharField(
        max_length=10,
        choices=PowerSource.choices
    )

    is_charging = models.BooleanField()

    is_online = models.BooleanField()

    movement_status = models.CharField(
        max_length=10,
        choices=MovementStatus.choices
    )

    device_status = models.CharField(
        max_length=15,
        choices=DeviceStatus.choices
    )

    # ==========================================
    # DEVICE CONFIGURATION
    # ==========================================

    sampling_interval = models.IntegerField()

    upload_interval = models.IntegerField()

    # ==========================================
    # DATE AND TIME INFORMATION
    # ==========================================

    last_reported_at = models.DateTimeField()

    manufactured_on = models.DateField()

    registered_on = models.DateField()

    # ==========================================
    # CONTACT INFORMATION
    # ==========================================

    contact_email = models.EmailField(
        max_length=254
    )

    contact_phone = models.CharField(
        max_length=16
    )

    description = models.CharField(
        max_length=500,
        blank=True
    )

    # ==========================================
    # SERVER-MANAGED FIELDS
    # ==========================================

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    is_deleted = models.BooleanField(
        default=False,
        db_default=False
    )

    deleted_at = models.DateTimeField(
        null=True,
        blank=True
    )

    # ==========================================
    # DATABASE CONFIGURATION
    # ==========================================

    class Meta:

        db_table = "devices"

        ordering = ["-created_at", "id"]

        # ======================================
        # DATABASE CHECK CONSTRAINTS
        # ======================================

        constraints = [

            # 1. Battery percentage: 0 to 100

            models.CheckConstraint(
                condition=Q(
                    battery_percentage__gte=0,
                    battery_percentage__lte=100
                ),
                name="device_battery_range"
            ),

            # 2. Signal strength: -120 to 0

            models.CheckConstraint(
                condition=Q(
                    signal_strength__gte=-120,
                    signal_strength__lte=0
                ),
                name="device_signal_range"
            ),

            # 3. Temperature: -80 to 100

            models.CheckConstraint(
                condition=Q(
                    temperature__gte=-80,
                    temperature__lte=100
                ),
                name="device_temperature_range"
            ),

            # 4. Humidity: 0 to 100

            models.CheckConstraint(
                condition=Q(
                    humidity__gte=0,
                    humidity__lte=100
                ),
                name="device_humidity_range"
            ),

            # 5. Latitude: -90 to 90

            models.CheckConstraint(
                condition=Q(
                    latitude__gte=-90,
                    latitude__lte=90
                ),
                name="device_latitude_range"
            ),

            # 6. Longitude: -180 to 180

            models.CheckConstraint(
                condition=Q(
                    longitude__gte=-180,
                    longitude__lte=180
                ),
                name="device_longitude_range"
            ),

            # 7. Allowed device types

            models.CheckConstraint(
                condition=Q(
                    device_type__in=[
                        "TF6",
                        "TF6S"
                    ]
                ),
                name="device_valid_type"
            ),

            # 8. Allowed location types

            models.CheckConstraint(
                condition=Q(
                    location_type__in=[
                        "GPS",
                        "WIFI",
                        "CELL"
                    ]
                ),
                name="device_valid_location"
            ),

            # 9. Allowed power sources

            models.CheckConstraint(
                condition=Q(
                    power_source__in=[
                        "BATTERY",
                        "EXTERNAL"
                    ]
                ),
                name="device_valid_power"
            ),

            # 10. Allowed movement statuses

            models.CheckConstraint(
                condition=Q(
                    movement_status__in=[
                        "MOVING",
                        "IDLE"
                    ]
                ),
                name="device_valid_movement"
            ),

            # 11. Allowed device statuses

            models.CheckConstraint(
                condition=Q(
                    device_status__in=[
                        "AVAILABLE",
                        "IN_TRIP",
                        "MAINTENANCE"
                    ]
                ),
                name="device_valid_status"
            ),

            # 12. Sampling interval: 1 to 1440

            models.CheckConstraint(
                condition=Q(
                    sampling_interval__gte=1,
                    sampling_interval__lte=1440
                ),
                name="device_sampling_range"
            ),

            # 13. Upload interval: 1 to 1440

            models.CheckConstraint(
                condition=Q(
                    upload_interval__gte=1,
                    upload_interval__lte=1440
                ),
                name="device_upload_range"
            ),

            # 14. Upload interval must be greater
            # than or equal to sampling interval

            models.CheckConstraint(
                condition=Q(
                    upload_interval__gte=F(
                        "sampling_interval"
                    )
                ),
                name="device_interval_order"
            ),

            # 15. Upload interval must be an exact
            # multiple of sampling interval
            # NullIf prevents division by zero

            models.CheckConstraint(
                condition=Exact(
                    Mod(
                        F("upload_interval"),
                        NullIf(
                            F("sampling_interval"),
                            Value(0)
                        )
                    ),
                    Value(0)
                ),
                name="device_interval_multiple"
            ),

            # 16. Charging is permitted only when
            # power source is EXTERNAL

            models.CheckConstraint(
                condition=(
                    Q(is_charging=False)
                    | Q(power_source="EXTERNAL")
                ),
                name="device_charging_power"
            ),

            # 17. Manufacturing date must be
            # on or before registration date

            models.CheckConstraint(
                condition=Q(
                    manufactured_on__lte=F(
                        "registered_on"
                    )
                ),
                name="device_manufacture_date_order"
            ),

            # 18. Registration date must be on or
            # before the UTC date of last_reported_at
            #
            # Corrected constraint:
            # Avoids datetime.timezone.utc
            # migration serialization error

            models.CheckConstraint(
                condition=Q(
                    registered_on__lte=Func(
                        F("last_reported_at"),
                        function="",
                        template=(
                            "(%(expressions)s "
                            "AT TIME ZONE 'UTC')::date"
                        ),
                        output_field=models.DateField()
                    )
                ),
                name="device_reported_date_order"
            ),

            # 19. Soft deletion consistency
            # Active device: deleted_at must be null
            # Deleted device: deleted_at must exist

            models.CheckConstraint(
                condition=(
                    Q(
                        is_deleted=False,
                        deleted_at__isnull=True
                    )
                    | Q(
                        is_deleted=True,
                        deleted_at__isnull=False
                    )
                ),
                name="device_deletion_consistency"
            ),

            # 20. Device ID format

            models.CheckConstraint(
                condition=Q(
                    device_id__regex=r"^MOCK-[A-Z0-9]{6,20}$"
                ),
                name="device_identifier_format"
            ),

            # 21. Serial number format

            models.CheckConstraint(
                condition=Q(
                    serial_number__regex=r"^[A-Z0-9]{8,30}$"
                ),
                name="device_serial_format"
            ),

            # 22. IMEI format: exactly 15 digits

            models.CheckConstraint(
                condition=Q(
                    imei__regex=r"^[0-9]{15}$"
                ),
                name="device_imei_format"
            ),

            # 23. ICCID format: 19 or 20 digits

            models.CheckConstraint(
                condition=Q(
                    iccid__regex=r"^[0-9]{19,20}$"
                ),
                name="device_iccid_format"
            ),

            # 24. Contact phone: E.164 format

            models.CheckConstraint(
                condition=Q(
                    contact_phone__regex=r"^\+[1-9][0-9]{7,14}$"
                ),
                name="device_phone_format"
            ),

        ]

        # ======================================
        # DATABASE INDEXES
        # ======================================

        indexes = [

            # Index active devices by status

            models.Index(
                fields=["device_status"],
                condition=Q(is_deleted=False),
                name="dev_active_status_idx"
            ),

            # Index active devices by type

            models.Index(
                fields=["device_type"],
                condition=Q(is_deleted=False),
                name="dev_active_type_idx"
            ),

            # Index active devices by reporting time

            models.Index(
                fields=["-last_reported_at"],
                condition=Q(is_deleted=False),
                name="dev_active_reported_idx"
            ),

            # Index active devices for default ordering

            models.Index(
                fields=["-created_at", "id"],
                condition=Q(is_deleted=False),
                name="dev_active_created_idx"
            ),

        ]

    # ==========================================
    # STRING REPRESENTATION
    # ==========================================

    def __str__(self):
        return f"{self.device_id} - {self.device_name}"