from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest
from utils import JsonUtil

class SchemaValidator(AbstractValidator):

    @classmethod
    def validate(cls, cmd : Digest):
        schema = JsonUtil.get_payload_schema_from_combined_schema()
        JsonUtil.validate_json_schema(instance=cmd.get_recipe(), schema=schema)
