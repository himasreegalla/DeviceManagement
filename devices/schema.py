
from rest_framework import serializers
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_view,
    extend_schema_serializer,
    OpenApiParameter,
    OpenApiResponse,
)
from drf_spectacular.types import OpenApiTypes
from .serializers import DeviceSerializer


class DeviceUpdateSerializer(DeviceSerializer):

    def get_fields(self):
        fields = super().get_fields()

        for field in ("device_id", "serial_number", "imei"):
            fields.pop(field, None)

        return fields


class DeviceResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    data = DeviceSerializer()


@extend_schema_serializer(many=False)
class DeviceListResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    count = serializers.IntegerField()
    page = serializers.IntegerField()
    page_size = serializers.IntegerField()
    results = DeviceSerializer(many=True)


class ErrorResponseSerializer(serializers.Serializer):
    success = serializers.BooleanField()
    message = serializers.CharField()
    errors = serializers.DictField(
        child=serializers.ListField(
            child=serializers.CharField()
        )
    )


FILTER_PARAMETERS = [
    OpenApiParameter(
        "search",
        str,
        description="Search by device ID, name or serial number."
    ),
    OpenApiParameter(
        "device_type",
        str,
        enum=["TF6", "TF6S"]
    ),
    OpenApiParameter(
        "device_status",
        str,
        enum=["AVAILABLE", "IN_TRIP", "MAINTENANCE"]
    ),
    OpenApiParameter(
        "is_online",
        str,
        enum=["true", "false"]
    ),
    OpenApiParameter(
        "is_charging",
        str,
        enum=["true", "false"]
    ),
    OpenApiParameter(
        "movement_status",
        str,
        enum=["MOVING", "IDLE"]
    ),
    OpenApiParameter(
        "location_type",
        str,
        enum=["GPS", "WIFI", "CELL"]
    ),
    OpenApiParameter(
        "battery_min",
        int,
        description="Minimum battery percentage: 0 to 100."
    ),
    OpenApiParameter(
        "battery_max",
        int,
        description="Maximum battery percentage: 0 to 100."
    ),
    OpenApiParameter(
        "temperature_min",
        OpenApiTypes.NUMBER,
        description="Minimum temperature: -80 to 100."
    ),
    OpenApiParameter(
        "temperature_max",
        OpenApiTypes.NUMBER,
        description="Maximum temperature: -80 to 100."
    ),
    OpenApiParameter(
        "reported_from",
        OpenApiTypes.DATETIME,
        description="Inclusive timezone-aware start timestamp."
    ),
    OpenApiParameter(
        "reported_to",
        OpenApiTypes.DATETIME,
        description="Inclusive timezone-aware end timestamp."
    ),
    OpenApiParameter(
        "ordering",
        str,
        enum=[
            "device_name",
            "-device_name",
            "battery_percentage",
            "-battery_percentage",
            "last_reported_at",
            "-last_reported_at",
            "created_at",
            "-created_at",
        ],
        default="-created_at"
    ),
    OpenApiParameter(
        "page",
        int,
        default=1,
        description="Positive page number."
    ),
    OpenApiParameter(
        "page_size",
        int,
        default=10,
        description="Number of records per page: 1 to 100."
    ),
]


device_api_schema = extend_schema_view(

    create=extend_schema(
        tags=["Devices"],
        summary="Register a device",
        description=(
            "Registers a synthetic cold chain device. "
            "All 30 client fields are required. "
            "Duplicate identifiers, including identifiers "
            "of soft-deleted devices, return HTTP 409."
        ),
        request=DeviceSerializer,
        parameters=[
            OpenApiParameter(
                "Location",
                str,
                location=OpenApiParameter.HEADER,
                response=[201],
                description="URL of the created device."
            )
        ],
        responses={
            201: DeviceResponseSerializer,
            400: ErrorResponseSerializer,
            409: ErrorResponseSerializer,
            415: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    ),

    list=extend_schema(
        tags=["Devices"],
        summary="List and filter devices",
        description=(
            "Returns active devices only. Supports searching, "
            "filtering, ordering and pagination. "
            "Soft-deleted devices are excluded. "
            "Filters are combined using AND. "
            "Invalid query parameters return HTTP 400. "
            "Empty results return HTTP 200."
        ),
        parameters=FILTER_PARAMETERS,
        responses={
            200: DeviceListResponseSerializer,
            400: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    ),

    retrieve=extend_schema(
        tags=["Devices"],
        summary="Retrieve a device by UUID",
        description=(
            "Returns a single active device. Missing and "
            "soft-deleted devices return HTTP 404."
        ),
        responses={
            200: DeviceResponseSerializer,
            404: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    ),

    update=extend_schema(
        tags=["Devices"],
        summary="Fully update a device",
        description=(
            "Requires all 27 mutable fields. "
            "Device ID, serial number and IMEI are immutable. "
            "Soft-deleted devices cannot be updated."
        ),
        request=DeviceUpdateSerializer,
        responses={
            200: DeviceResponseSerializer,
            400: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
            409: ErrorResponseSerializer,
            415: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    ),

    partial_update=extend_schema(
        tags=["Devices"],
        summary="Partially update a device",
        description=(
            "Accepts a non-empty subset of mutable fields. "
            "Omitted fields remain unchanged. "
            "Validation is applied to the merged device state."
        ),
        request=DeviceUpdateSerializer(partial=True),
        responses={
            200: DeviceResponseSerializer,
            400: ErrorResponseSerializer,
            404: ErrorResponseSerializer,
            409: ErrorResponseSerializer,
            415: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    ),

    destroy=extend_schema(
        tags=["Devices"],
        summary="Soft-delete a device",
        description=(
            "Marks the device as deleted without physically "
            "removing its PostgreSQL row. "
            "IN_TRIP devices cannot be deleted. "
            "Deleted identifiers cannot be reused. "
            "Repeated deletion returns HTTP 404."
        ),
        responses={
            204: OpenApiResponse(
                description="Device soft-deleted. No response body."
            ),
            404: ErrorResponseSerializer,
            409: ErrorResponseSerializer,
            500: ErrorResponseSerializer,
        }
    ),
)
