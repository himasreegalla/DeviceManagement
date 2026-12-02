# Device Management - Database ER Diagram

Database: thinxfresh_assignment
Table: devices
Database Engine: PostgreSQL

```mermaid
erDiagram
    devices {
        uuid id PK
        varchar device_id UK
        varchar device_name
        varchar device_type
        varchar serial_number UK
        varchar imei UK
        varchar iccid UK
        varchar manufacturer
        varchar model_number
        varchar hardware_version
        varchar firmware_version
        smallint battery_percentage
        smallint signal_strength
        numeric temperature
        numeric humidity
        numeric latitude
        numeric longitude
        varchar location_type
        varchar power_source
        boolean is_charging
        boolean is_online
        varchar movement_status
        varchar device_status
        integer sampling_interval
        integer upload_interval
        timestamptz last_reported_at
        date manufactured_on
        date registered_on
        varchar contact_email
        varchar contact_phone
        varchar description
        timestamptz created_at
        timestamptz updated_at
        boolean is_deleted
        timestamptz deleted_at
    }
```

## Database Constraints

- UUID primary key.
- Unique device_id, serial_number, imei and iccid.
- Mandatory client fields are non-null.
- Numeric range constraints.
- Enum constraints.
- Sampling and upload interval compatibility.
- Charging and power source compatibility.
- Date ordering constraints.
- Soft-delete consistency constraints.
- Partial indexes for active device queries.

## Soft Deletion

DELETE does not physically remove records.
Deleted records remain in PostgreSQL with is_deleted=true
and deleted_at populated.

Deleted device identifiers remain unique and cannot be reused.