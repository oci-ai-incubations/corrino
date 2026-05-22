# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from api.control_plane.digest import Digest
from utils import JsonUtil

from .abstract_validator import AbstractValidator


class SchemaValidator(AbstractValidator):
    @classmethod
    def validate(cls, cmd: Digest):
        recipe = cmd.get_recipe()

        # If deployment_group is present, validate against the full schema
        if "deployment_group" in recipe:
            schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")
            JsonUtil.validate_json_schema(instance=recipe, schema=schema)
        else:
            # Otherwise, use the existing payload schema validation
            schema = JsonUtil.get_payload_schema_from_combined_schema()
            JsonUtil.validate_json_schema(instance=recipe, schema=schema)
