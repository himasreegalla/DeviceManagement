
from datetime import timedelta
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.utils import timezone
from rest_framework.test import APITestCase
from devices.models import Device


IMMUTABLE = (
    "device_id",
    "serial_number",
    "imei",
)


def luhn_valid(value):
    digits = [int(c) for c in reversed(value)]

    return sum(
        (2 * d - 9 if d > 4 else 2 * d) if i % 2 else d
        for i, d in enumerate(digits)
    ) % 10 == 0


def make_payload(n=1):
    prefix = f"{n:014d}"

    imei = next(
        prefix + str(digit)
        for digit in range(10)
        if luhn_valid(prefix + str(digit))
    )

    return {
        "device_id": f"MOCK-TF6{n:05d}",
        "device_name": f"Cold Chain Tracker {n:02d}",
        "device_type": "TF6",
        "serial_number": f"MOCKSN{n:06d}",
        "imei": imei,
        "iccid": f"{n:019d}",
        "manufacturer": "Demo Devices",
        "model_number": "TF6-PRIME",
        "hardware_version": "1.1",
        "firmware_version": "1.0.19",
        "battery_percentage": 85,
        "signal_strength": -68,
        "temperature": 5.25,
        "humidity": 62.5,
        "latitude": 13.034607,
        "longitude": 77.623421,
        "location_type": "WIFI",
        "power_source": "BATTERY",
        "is_charging": False,
        "is_online": True,
        "movement_status": "IDLE",
        "device_status": "AVAILABLE",
        "sampling_interval": 5,
        "upload_interval": 15,
        "last_reported_at": "2026-11-30T08:30:00Z",
        "manufactured_on": "2026-01-10",
        "registered_on": "2026-11-01",
        "contact_email": "operator@example.com",
        "contact_phone": "+12025550101",
        "description": "Mock tracker for cold chain API testing.",
    }


class DeviceAPITests(APITestCase):

    def setUp(self):
        self.url = "/api/v1/devices/"
        self.payload = make_payload()

        self.assertEqual(connection.vendor, "postgresql")

    def create(self, n=1, **overrides):
        return self.client.post(
            self.url,
            dict(make_payload(n), **overrides),
            format="json",
        )

    def detail(self, device):
        return f"{self.url}{device['id']}/"

    def assert_error(self, response, status, field=None):
        self.assertEqual(
            response.status_code,
            status,
            response.content,
        )

        self.assertFalse(response.data["success"])
        self.assertIn("message", response.data)

        if field:
            self.assertIn(field, response.data["errors"])

    # TEST 01: Valid creation and retrieval

    def test_create_and_retrieve(self):
        response = self.create()

        self.assertEqual(
            response.status_code, 201, response.content
        )

        data = response.data["data"]

        self.assertEqual(len(data), 35)

        self.assertTrue(
            response["Location"].endswith(self.detail(data))
        )

        self.assertEqual(Device.objects.count(), 1)

        retrieved = self.client.get(self.detail(data))

        self.assertEqual(retrieved.status_code, 200)

        self.assertEqual(
            retrieved.data["data"]["device_id"],
            self.payload["device_id"],
        )

        self.assertIsInstance(
            response.json()["data"]["temperature"],
            (int, float),
        )

        self.assertIsNone(data["deleted_at"])

    # TEST 02: Mandatory fields

    def test_all_fields_required(self):
        for field in self.payload:
            with self.subTest(field=field):
                payload = dict(self.payload)
                del payload[field]

                self.assert_error(
                    self.client.post(
                        self.url, payload, format="json"
                    ),
                    400,
                    field,
                )

        self.assertEqual(Device.objects.count(), 0)

    # TEST 03: Invalid field values

    def test_invalid_fields(self):
        cases = [
            ("device_name", None),
            ("device_name", " x "),
            ("description", None),
            ("device_type", "TF7"),
            ("imei", "000000000000019"),
            ("iccid", 123),
            ("serial_number", "abc12345"),
            ("device_id", "real-device"),
            ("contact_email", "bad"),
            ("contact_phone", "12345678"),
            ("manufacturer", "x"),
            ("model_number", "a b"),
            ("hardware_version", "1"),
            ("firmware_version", "1.0"),
            ("battery_percentage", 101),
            ("battery_percentage", "20"),
            ("battery_percentage", True),
            ("battery_percentage", 10.0),
            ("signal_strength", -121),
            ("temperature", 100.01),
            ("temperature", "5.25"),
            ("temperature", 5.123),
            ("humidity", -0.01),
            ("latitude", 90.000001),
            ("longitude", -180.000001),
            ("longitude", 12.1234567),
            ("is_charging", "false"),
            ("is_online", 1),
            ("location_type", "WiFi"),
            ("movement_status", "STOP"),
            ("power_source", "USB"),
            ("device_status", "IN_TRIP"),
            ("sampling_interval", 0),
            ("upload_interval", 1441),
            ("registered_on", "2026-02-30"),
            ("last_reported_at", "2026-11-30T08:30:00"),
            (
                "registered_on",
                (
                    timezone.now().date()
                    + timedelta(days=1)
                ).isoformat(),
            ),
            ("manufactured_on", "2026-11-02"),
            ("unknown", 1),
            ("id", "anything"),
        ]

        for field, value in cases:
            with self.subTest(field=field, value=value):
                self.assert_error(
                    self.create(**{field: value}),
                    400,
                    field,
                )

        self.assertEqual(Device.objects.count(), 0)

    # TEST 04: Cross-field validation

    def test_cross_field_rules(self):
        cases = [
            (
                {"sampling_interval": 7},
                "upload_interval",
            ),
            (
                {"upload_interval": 4},
                "upload_interval",
            ),
            (
                {"is_charging": True},
                "is_charging",
            ),
            (
                {
                    "registered_on": "2026-11-30",
                    "last_reported_at":
                        "2026-11-30T00:15:00+01:00",
                },
                "registered_on",
            ),
            (
                {
                    "last_reported_at": (
                        timezone.now() + timedelta(days=1)
                    ).isoformat()
                },
                "last_reported_at",
            ),
        ]

        for changes, field in cases:
            with self.subTest(changes=changes):
                self.assert_error(
                    self.create(**changes), 400, field
                )

        self.assertEqual(Device.objects.count(), 0)

    # TEST 05: Boundary values and whitespace

    def test_boundaries_and_trim(self):
        response = self.create(
            1,
            battery_percentage=0,
            signal_strength=-120,
            temperature=-80,
            humidity=0,
            latitude=-90,
            longitude=-180,
            sampling_interval=1,
            upload_interval=1440,
            description=" ",
            device_name="  Tracker  ",
        )

        self.assertEqual(
            response.status_code, 201, response.content
        )

        self.assertEqual(
            response.data["data"]["description"], ""
        )

        self.assertEqual(
            response.data["data"]["device_name"], "Tracker"
        )

        response = self.create(
            2,
            battery_percentage=100,
            signal_strength=0,
            temperature=100,
            humidity=100,
            latitude=90,
            longitude=180,
            sampling_interval=1440,
            upload_interval=1440,
        )

        self.assertEqual(
            response.status_code, 201, response.content
        )

    # TEST 06: Duplicate identifiers

    def test_duplicate_each_identifier(self):
        self.assertEqual(self.create().status_code, 201)

        for field in (
            "device_id",
            "imei",
            "iccid",
            "serial_number",
        ):
            with self.subTest(field=field):
                self.assert_error(
                    self.create(
                        2, **{field: self.payload[field]}
                    ),
                    409,
                    field,
                )

        self.assertEqual(Device.objects.count(), 1)

    # TEST 07: PUT and PATCH

    def test_put_and_patch(self):
        original = self.create().data["data"]
        url = self.detail(original)

        full = {
            k: v
            for k, v in self.payload.items()
            if k not in IMMUTABLE
        }

        full.update(
            device_name="Updated Cold Chain Tracker 01",
            battery_percentage=75,
        )

        response = self.client.put(
            url, full, format="json"
        )

        self.assertEqual(
            response.status_code, 200, response.content
        )

        for field in (*IMMUTABLE, "created_at", "id"):
            self.assertEqual(
                response.data["data"][field],
                original[field],
            )

        del full["description"]

        self.assert_error(
            self.client.put(url, full, format="json"),
            400,
            "description",
        )

        self.assert_error(
            self.client.patch(
                url,
                {"is_charging": True},
                format="json",
            ),
            400,
            "is_charging",
        )

        self.assert_error(
            self.client.patch(
                url,
                {"sampling_interval": 7},
                format="json",
            ),
            400,
            "upload_interval",
        )

        self.assert_error(
            self.client.patch(
                url,
                {"device_id": original["device_id"]},
                format="json",
            ),
            400,
            "device_id",
        )

        self.assert_error(
            self.client.patch(url, {}, format="json"),
            400,
        )

        self.assert_error(
            self.client.patch(
                url,
                {"updated_at": original["updated_at"]},
                format="json",
            ),
            400,
            "updated_at",
        )

        unchanged = self.client.get(url).data["data"]

        self.assertEqual(
            unchanged["battery_percentage"], 75
        )

        self.assertEqual(
            unchanged["sampling_interval"], 5
        )

        self.assertFalse(unchanged["is_charging"])

        response = self.client.patch(
            url,
            {"battery_percentage": 70},
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["data"]["device_name"],
            "Updated Cold Chain Tracker 01",
        )

        self.assertEqual(
            response.data["data"]["sampling_interval"], 5
        )

        self.assertEqual(
            response.data["data"]["battery_percentage"], 70
        )

        response = self.client.patch(
            url,
            {
                "power_source": "EXTERNAL",
                "is_charging": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

    # TEST 08: Filtering and pagination

    def test_list_filters_and_pagination(self):
        call_command("seed_devices")
        call_command("seed_devices")

        self.assertEqual(Device.objects.count(), 5)

        response = self.client.get(
            self.url,
            {
                "device_type": "TF6",
                "is_online": "true",
                "battery_max": "20",
            },
        )

        self.assertEqual(
            response.status_code, 200, response.content
        )

        self.assertEqual(
            [
                r["device_id"]
                for r in response.data["results"]
            ],
            ["MOCK-TF600003"],
        )

        response = self.client.get(
            self.url,
            {
                "page_size": 2,
                "ordering": "battery_percentage",
            },
        )

        self.assertEqual(response.data["count"], 5)

        self.assertEqual(
            [
                r["battery_percentage"]
                for r in response.data["results"]
            ],
            [10, 15],
        )

        response = self.client.get(
            self.url, {"page": 999}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])

        response = self.client.get(
            self.url, {"search": "tRaCkEr"}
        )

        self.assertEqual(response.data["count"], 5)

        cases = [
            ({"device_type": "TF6"}, 3),
            ({"device_status": "AVAILABLE"}, 3),
            ({"is_online": "true"}, 3),
            ({"is_charging": "false"}, 5),
            ({"movement_status": "IDLE"}, 5),
            ({"location_type": "WIFI"}, 5),
            (
                {"battery_min": 0, "battery_max": 20},
                2,
            ),
            (
                {
                    "temperature_min": 5,
                    "temperature_max": 8,
                },
                3,
            ),
            (
                {
                    "reported_from": "2026-11-30T00:00:00Z",
                    "reported_to": "2026-11-30T23:59:59Z",
                },
                5,
            ),
        ]

        for params, expected in cases:
            with self.subTest(params=params):
                result = self.client.get(
                    self.url, params
                )

                self.assertEqual(
                    result.status_code,
                    200,
                    result.content,
                )

                self.assertEqual(
                    result.data["count"], expected
                )

        invalid_queries = [
            "battery_min=50&battery_max=20",
            "is_online=True",
            "page=0",
            "page_size=101",
            "ordering=imei",
            "foo=bar",
            "page=1&page=2",
            "device_type=TF7",
            "temperature_min=101",
            "reported_from=2026-11-30T00:00:00",
        ]

        for query in invalid_queries:
            with self.subTest(query=query):
                self.assert_error(
                    self.client.get(
                        self.url + "?" + query
                    ),
                    400,
                )

    # TEST 09: Soft deletion and seed idempotency

    def test_soft_delete_and_reseed(self):
        call_command("seed_devices")

        trip = Device.objects.get(
            device_status="IN_TRIP"
        )

        self.assert_error(
            self.client.delete(
                self.detail({"id": trip.pk})
            ),
            409,
        )

        trip.refresh_from_db()
        self.assertFalse(trip.is_deleted)

        eligible = Device.objects.get(
            device_id=self.payload["device_id"]
        )

        url = self.detail({"id": eligible.pk})

        response = self.client.delete(url)

        self.assertEqual(response.status_code, 204)
        self.assertEqual(response.content, b"")

        eligible.refresh_from_db()

        self.assertTrue(eligible.is_deleted)
        self.assertIsNotNone(eligible.deleted_at)

        self.assertEqual(
            eligible.updated_at,
            eligible.deleted_at,
        )

        for method in ("get", "put", "patch", "delete"):
            with self.subTest(method=method):
                self.assert_error(
                    getattr(self.client, method)(url),
                    404,
                )

        response = self.client.get(self.url)

        self.assertEqual(response.data["count"], 4)

        self.assert_error(self.create(), 409)

        for field in (
            "device_id",
            "imei",
            "iccid",
            "serial_number",
        ):
            with self.subTest(field=field):
                self.assert_error(
                    self.create(
                        6, **{field: self.payload[field]}
                    ),
                    409,
                    field,
                )

        call_command("seed_devices")

        self.assertEqual(Device.objects.count(), 5)

        eligible.refresh_from_db()

        self.assertTrue(eligible.is_deleted)

    # TEST 10: Invalid HTTP requests

    def test_malformed_and_unsupported_requests(self):
        self.assert_error(
            self.client.post(
                self.url,
                "{",
                content_type="application/json",
            ),
            400,
        )

        self.assert_error(
            self.client.post(
                self.url,
                '{"temperature": NaN}',
                content_type="application/json",
            ),
            400,
        )

        self.assert_error(
            self.client.post(
                self.url,
                "x=y",
                content_type="text/plain",
            ),
            415,
        )

        self.assert_error(
            self.client.delete(self.url),
            405,
        )

    # TEST 11: PostgreSQL database constraints

    def test_database_constraints(self):
        self.assertEqual(self.create().status_code, 201)

        row = Device.objects.get()

        invalid_changes = [
            {"battery_percentage": 101},
            {"device_type": "X"},
            {"sampling_interval": 0},
            {"sampling_interval": 7},
            {"is_charging": True},
            {"is_deleted": True},
        ]

        for changes in invalid_changes:
            with self.subTest(changes=changes):
                with self.assertRaises(IntegrityError):
                    with transaction.atomic():
                        Device.objects.filter(
                            pk=row.pk
                        ).update(**changes)

        row.refresh_from_db()

        self.assertEqual(row.battery_percentage, 85)
