from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest
from utils import JsonUtil

class SchemaValidator(AbstractValidator):

    @classmethod
    def validate(cls, cmd : Digest):
        schema = JsonUtil.get_json_schema_file_contents("payload.schema.json")
        JsonUtil.validate_json_schema(instance=cmd.get_recipe(), schema=schema)
