from .abstract_validator import AbstractValidator
from api.control_plane.digest import Digest
from utils import JsonUtil

class SchemaValidator(AbstractValidator):

    @classmethod
    def validate(cls, cmd : Digest):
        recipe = cmd.get_recipe()
        
        # If deployment_groups is present, validate against the full schema
        if 'deployment_groups' in recipe:
            schema = JsonUtil.get_json_schema_file_contents("combined_schema.json")
            JsonUtil.validate_json_schema(instance=recipe, schema=schema)
        else:
            # Otherwise, use the existing payload schema validation
            schema = JsonUtil.get_payload_schema_from_combined_schema()
            JsonUtil.validate_json_schema(instance=recipe, schema=schema)
