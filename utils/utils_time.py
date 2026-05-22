# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from datetime import UTC, datetime


class TimeUtil:
    @classmethod
    def get_now_timestamp(cls):
        return datetime.now().timestamp()

    @classmethod
    def datetime_to_iso_format(cls, value: datetime):
        iso_format = value.isoformat()
        return iso_format.replace("+00:00", "Z")

    @classmethod
    def get_now_utc(cls):
        return datetime.now(UTC)
