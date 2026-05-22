# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import json

from django.utils.dateformat import datetime


class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if hasattr(obj, "__dict__"):
            result = obj.__dict__
            return result

        if isinstance(obj, datetime):
            result = obj.strftime("%m/%d/%Y, %H:%M:%S")
            return result

        return {}
