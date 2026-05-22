# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import copy
import json
import logging

from django.conf import settings
from jsonschema import exceptions, validate

from api.exceptions import RecipeSchemaValidationError
from utils.utils_json_encoder import CustomJSONEncoder


class JsonUtil:
    @classmethod
    def validate_json_schema(cls, instance, schema):
        try:
            validate(instance=instance, schema=schema)
        except exceptions.ValidationError as ve:
            raise RecipeSchemaValidationError(ve.message) from ve

    @classmethod
    def get_json_schema_file_contents(cls, template_name):
        filepath = f"{settings.CP_JSON_SCHEMA_DIR}{template_name}"
        return cls.load_from_file(filepath=filepath)

    @classmethod
    def get_payload_schema_from_combined_schema(cls):
        """
        Extracts the payload schema from the combined_schema.json file.
        Uses the schema defined in $defs.recipe_payload for validation.
        """
        combined_schema = cls.get_json_schema_file_contents("combined_schema.json")

        # Extract the schema from $defs/recipe_payload
        recipe_payload_def = combined_schema.get("$defs", {}).get("recipe_payload", {})

        payload_schema = {
            "$schema": combined_schema.get("$schema"),
            "$id": "payloadSchema",
            "title": "payloadSchema",
            "description": "payloadSchema",
            "type": "object",
            "properties": recipe_payload_def.get("properties", {}),
            "required": recipe_payload_def.get("required", []),
            "additionalProperties": False,
        }

        return payload_schema

    @classmethod
    def get_secrets_payload_from_secrets_schema(cls):
        """
        Loads the secrets payload schema from the separate secrets_payload.schema.json file.
        """
        return cls.get_json_schema_file_contents("secrets_payload_schema.json")

    @classmethod
    def get_json_schema_example_file_contents(cls, example_name, example_subdir):
        filepath = f"{settings.CP_JSON_SCHEMA_DIR}{example_subdir}{example_name}"
        return cls.load_from_file(filepath=filepath)

    @classmethod
    def normalize_oci_response(cls, data):
        """
        OCI SDK results are typically returned as nested structures of non-JSON serializable class instances.
        Those classes have a __str__ impl to return non-class representation in json string format.
        We take that output and reload it to pass to downstream serialization.
        """
        classless_payload = json.loads(str(data))
        return classless_payload

    @classmethod
    def load_from_file(cls, filepath):
        with open(filepath) as f:
            return json.load(f)

    @classmethod
    def dumps(cls, dict_or_list):
        return json.dumps(dict_or_list, indent=2, cls=CustomJSONEncoder)

    @classmethod
    def dump(cls, dict_or_list, filepath):
        with open(filepath, "w") as f:
            json.dump(dict_or_list, indent=2, fp=f, cls=CustomJSONEncoder)

    @classmethod
    def loads(cls, string: str):
        return json.loads(string)

    @classmethod
    def loads_if_json(cls, string: str):
        try:
            return json.loads(string)
        except Exception:
            logging.debug(f"loads_if_is_json / not valid JSON / {string}")
            return None

    @classmethod
    def stringify(cls, string):
        """
        Converts a string (possibly containing Unicode" to a format that can we set as a json string rvalue.
        """
        return json.dumps(string)

    # @classmethod
    # def make_json_substitutions(cls, cmd, content):
    #     """
    #     Assumption: the keys to replace in templates are expressed within the template
    #     content in the form of '<key>' because the expected input is JSON.
    #     """
    #
    #     parts = re.split('<|>',string=content)
    #
    #     for index, part in enumerate(parts):
    #         part = part.strip()
    #
    #         if len(part) == 0 or ' ' in part:
    #             continue
    #
    #         substitution = cmd.get_step_data(part)
    #         if substitution:
    #             if isinstance(substitution, dict) or isinstance(substitution, list):
    #                 substitution = JsonUtil.dumps(substitution)
    #
    #             parts[index] = substitution
    #
    #     return ''.join(parts)


class DictUtil:
    @classmethod
    def get_dictionary_value(cls, dictionary: dict, target_key: str):
        """
        Recursive method to find value within a dictionary which may also have nested lists / dictionaries.
        :param dictionary: the dictionary to scan
        :param target_key: the key we are looking for
        :return: If a target_key exists multiple times in the dictionary, the first one found will be returned.
        """

        target_value = dictionary.get(target_key)
        if target_value is not None:
            return target_value

        for _key, value in dictionary.items():
            if isinstance(value, dict):
                target_value = cls.get_dictionary_value(dictionary=value, target_key=target_key)
                if target_value is not None:
                    return target_value

            elif isinstance(value, list):
                for entry in value:
                    if isinstance(entry, dict):
                        target_value = cls.get_dictionary_value(dictionary=entry, target_key=target_key)
                        if target_value is not None:
                            return target_value

    @classmethod
    def set_dictionary_value(cls, dictionary: dict, target_key: str, new_value):
        """ """

        target_value = dictionary.get(target_key)
        if target_value:
            dictionary[target_key] = new_value
            return target_value, new_value

        for _key, value in dictionary.items():
            if isinstance(value, dict):
                target_value = cls.get_dictionary_value(dictionary=value, target_key=target_key)
                if target_value:
                    return target_value

            elif isinstance(value, list):
                for entry in value:
                    if isinstance(entry, dict):
                        target_value = cls.get_dictionary_value(dictionary=entry, target_key=target_key)
                        if target_value:
                            return target_value

    @classmethod
    def get_dict_containing_value(cls, anything, target_value: str):
        """ """

        if isinstance(anything, dict):
            for _key, value in anything.items():
                if value == target_value:
                    return anything

                target_dict = cls.get_dict_containing_value(anything=value, target_value=target_value)
                if target_dict is not None:
                    return target_dict

        elif isinstance(anything, list):
            for entry in anything:
                target_dict = cls.get_dict_containing_value(anything=entry, target_value=target_value)
                if target_dict is not None:
                    return target_dict

    @classmethod
    def merge_dictionaries(cls, a: dict, b: dict, path=None):
        """
        Recursive routine
        Improvement over dict.update() which does not handle nested dictionary merging.
        """

        if not path:
            path = []

        for key in b:
            if key in a:
                if isinstance(a[key], dict) and isinstance(b[key], dict):
                    cls.merge_dictionaries(a[key], b[key], path + [str(key)])

                elif a[key] != b[key]:
                    raise Exception("Conflict at " + ".".join(path + [str(key)]))
            else:
                a[key] = b[key]

        return a

    @classmethod
    def merge_dictionaries_out_of_place(cls, a: dict, b: dict) -> dict:
        """
        Recursive out-of-place merge of 2 dictionaries.
        """
        merged = copy.deepcopy(a)
        for k, v in b.items():
            if k in merged and isinstance(merged[k], dict) and isinstance(v, dict):
                merged[k] = cls.merge_dictionaries_out_of_place(merged[k], v)
            else:
                merged[k] = v
        return merged
