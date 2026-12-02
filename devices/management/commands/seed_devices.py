from datetime import date, datetime, timezone
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from devices.models import Device


class Command(BaseCommand):

    help = "Seed five synthetic cold chain monitoring devices."

    @transaction.atomic
    def handle(self, *args, **options):

        mock_devices = [
            (1, "TF6", 85, True, "AVAILABLE", "5.25"),
            (2, "TF6S", 70, True, "IN_TRIP", "6.20"),
            (3, "TF6", 15, True, "AVAILABLE", "9.80"),
            (4, "TF6S", 10, False, "MAINTENANCE", "3.50"),
            (5, "TF6", 45, False, "AVAILABLE", "7.10"),
        ]

        created_count = 0
        skipped_count = 0

        for (
            number,
            device_type,
            battery,
            is_online,
            device_status,
            temperature
        ) in mock_devices:

            device_id = f"MOCK-TF6{number:05d}"

            device, created = Device.objects.get_or_create(

                device_id=device_id,

                defaults={

                    "device_name":
                        f"Cold Chain Tracker {number:02d}",

                    "device_type": device_type,

                    "serial_number":
                        f"MOCKSN{number:06d}",

                    "imei": self.generate_imei(number),

                    "iccid": f"{number:019d}",

                    "manufacturer": "Demo Devices",

                    "model_number":
                        f"{device_type}-PRIME",

                    "hardware_version": "1.1",

                    "firmware_version": "1.0.19",

                    "battery_percentage": battery,

                    "signal_strength": -68,

                    "temperature": Decimal(temperature),

                    "humidity": Decimal("62.50"),

                    "latitude": Decimal("13.034607"),

                    "longitude": Decimal("77.623421"),

                    "location_type": "WIFI",

                    "power_source": "BATTERY",

                    "is_charging": False,

                    "is_online": is_online,

                    "movement_status": "IDLE",

                    "device_status": device_status,

                    "sampling_interval": 5,

                    "upload_interval": 15,

                    "last_reported_at": datetime(
                        2026,
                        11,
                        30,
                        8,
                        30,
                        tzinfo=timezone.utc
                    ),

                    "manufactured_on": date(
                        2026, 1, 10
                    ),

                    "registered_on": date(
                        2026, 11, 1
                    ),

                    "contact_email":
                        f"operator{number}@example.com",

                    "contact_phone":
                        f"+120255501{number:02d}",

                    "description":
                        "Synthetic cold chain tracker."
                }
            )

            if created:

                created_count += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created: {device_id}"
                    )
                )

            else:

                skipped_count += 1

                if device.is_deleted:

                    self.stdout.write(
                        self.style.WARNING(
                            f"Skipped deleted device: {device_id}"
                        )
                    )

                else:

                    self.stdout.write(
                        self.style.WARNING(
                            f"Skipped existing device: {device_id}"
                        )
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"\nSeeding completed."
                f"\nCreated: {created_count}"
                f"\nSkipped: {skipped_count}"
            )
        )

    @staticmethod
    def generate_imei(number):

        base = f"{number:014d}"

        total = 0

        for index, character in enumerate(base):

            digit = int(character)

            if index % 2 == 1:

                digit *= 2

                if digit > 9:
                    digit -= 9

            total += digit

        check_digit = (10 - total % 10) % 10

        return base + str(check_digit)