
from datetime import datetime, timezone



class TimeUtil(object):

    @classmethod
    def get_now_timestamp(cls):
        return datetime.now().timestamp()


    @classmethod
    def datetime_to_iso_format(cls, value: datetime):
        iso_format = value.isoformat()
        return iso_format.replace("+00:00", "Z")

    @classmethod
    def get_now_utc(cls):
        return datetime.now(timezone.utc)
