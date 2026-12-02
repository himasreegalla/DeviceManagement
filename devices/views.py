import uuid

from .schema import device_api_schema
from django.db import IntegrityError, transaction
from django.utils import timezone

from rest_framework import status, viewsets
from rest_framework.exceptions import NotFound
from rest_framework.response import Response
from rest_framework.reverse import reverse

from .models import Device
from .serializers import DeviceSerializer
from .filters import filter_devices
from .pagination import paginate_devices
from .exceptions import ConflictError


def handle_integrity_error(exc):

    cause = exc.__cause__

    sqlstate = getattr(cause, "sqlstate", None)

    # PostgreSQL unique constraint violation

    if sqlstate == "23505":

        diagnostic = getattr(cause, "diag", None)

        constraint = getattr(
            diagnostic,
            "constraint_name",
            ""
        ) or ""

        for field_name in (
            "device_id",
            "serial_number",
            "imei",
            "iccid"
        ):

            if field_name in constraint:
                raise ConflictError({
                    field_name: [
                        "A device with this identifier already exists."
                    ]
                }) from exc

        raise ConflictError({
            "non_field_errors": [
                "A device with this unique identifier already exists."
            ]
        }) from exc

    raise exc

@device_api_schema
class DeviceViewSet(viewsets.GenericViewSet):

    serializer_class = DeviceSerializer

    queryset = Device.objects.filter(
        is_deleted=False
    )

    # ======================================
    # COMMON METHODS
    # ======================================

    def get_active_device(self, pk, lock=False):

        try:
            device_uuid = uuid.UUID(str(pk))

        except (ValueError, TypeError):
            raise NotFound("Device not found.")

        queryset = self.get_queryset()

        if lock:
            queryset = queryset.select_for_update()

        try:
            return queryset.get(pk=device_uuid)

        except Device.DoesNotExist:
            raise NotFound("Device not found.")

    def success_response(
        self,
        device,
        response_status=status.HTTP_200_OK,
        headers=None
    ):

        serializer = self.get_serializer(device)

        return Response(
            {
                "success": True,
                "data": serializer.data
            },
            status=response_status,
            headers=headers
        )

    # ======================================
    # 1. POST - CREATE DEVICE
    # ======================================

    def create(self, request):

        serializer = self.get_serializer(
            data=request.data
        )

        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():

                device = serializer.save()

        except IntegrityError as exc:
            handle_integrity_error(exc)

        location = reverse(
            "device-detail",
            kwargs={"pk": device.pk},
            request=request
        )

        return self.success_response(
            device,
            response_status=status.HTTP_201_CREATED,
            headers={"Location": location}
        )

    # ======================================
    # 2. GET - LIST DEVICES
    # ======================================

    def list(self, request):

        queryset = self.get_queryset()

        queryset, page, page_size = filter_devices(
            queryset,
            request.query_params
        )

        paginated = paginate_devices(
            queryset,
            page,
            page_size
        )

        serializer = self.get_serializer(
            paginated["results"],
            many=True
        )

        return Response(
            {
                "success": True,
                "count": paginated["count"],
                "page": paginated["page"],
                "page_size": paginated["page_size"],
                "results": serializer.data
            },
            status=status.HTTP_200_OK
        )

    # ======================================
    # 3. GET - RETRIEVE DEVICE
    # ======================================

    def retrieve(self, request, pk=None):

        device = self.get_active_device(pk)

        return self.success_response(device)

    # ======================================
    # COMMON UPDATE METHOD
    # ======================================

    def perform_device_update(
        self,
        request,
        pk,
        partial=False
    ):

        try:
            with transaction.atomic():

                device = self.get_active_device(
                    pk,
                    lock=True
                )

                serializer = self.get_serializer(
                    device,
                    data=request.data,
                    partial=partial
                )

                serializer.is_valid(
                    raise_exception=True
                )

                device = serializer.save()

        except IntegrityError as exc:
            handle_integrity_error(exc)

        return self.success_response(device)

    # ======================================
    # 4. PUT - FULL UPDATE
    # ======================================

    def update(self, request, pk=None):

        return self.perform_device_update(
            request,
            pk,
            partial=False
        )

    # ======================================
    # 5. PATCH - PARTIAL UPDATE
    # ======================================

    def partial_update(self, request, pk=None):

        return self.perform_device_update(
            request,
            pk,
            partial=True
        )

    # ======================================
    # 6. DELETE - SOFT DELETE
    # ======================================

    def destroy(self, request, pk=None):

        with transaction.atomic():

            device = self.get_active_device(
                pk,
                lock=True
            )

            if (
                device.device_status
                == Device.DeviceStatus.IN_TRIP
            ):

                raise ConflictError({
                    "device_status": [
                        "An IN_TRIP device cannot be deleted."
                    ]
                })

            now = timezone.now()

            Device.objects.filter(
                pk=device.pk
            ).update(
                is_deleted=True,
                deleted_at=now,
                updated_at=now
            )

        return Response(
            status=status.HTTP_204_NO_CONTENT
        )