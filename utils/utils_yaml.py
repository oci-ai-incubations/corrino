import logging

from django.conf import settings
from yaml import load, dump, load_all, SafeLoader
from yaml import Loader

logger = logging.getLogger("app")


class YamlUtil(object):

    # @classmethod
    # def get_canonical_name(cls, name):
    #     return name.lower().replace(' ', '-')
    #
    # @classmethod
    # def hydrate(cls, template, variables):
    #     text = cls.get_yaml_template_contents(template_name=template)
    #     text, substituted = cls.perform_variable_substitution(variables, text)
    #     if substituted:
    #         return load(text, Loader=SafeLoader)
    #
    #     return ''

    @classmethod
    def load_yaml(cls, text):
        return load(text, Loader=SafeLoader)


    @classmethod
    def load_all_yaml(cls, text):
        return load_all(text, Loader=SafeLoader)


    @classmethod
    def dump_yaml(cls, data):
        return dump(data)


    # @classmethod
    # def perform_variable_substitution(cls, variables: dict, text: str):
    #
    #     substituted = False
    #     for key, value in variables.items():
    #
    #         if value is None:
    #             continue
    #
    #         if key.startswith('$') is False:
    #             key = f'${key}'
    #
    #         if text.count(key) > 0:
    #             substituted = True
    #             text = text.replace(key, str(value))
    #
    #     return text, substituted


    # @classmethod
    # def is_substitution_marker_present(cls, text: str):
    #
    #     return text.find('$') != -1
    #


    @classmethod
    def get_yaml_template_contents(cls, template_name):

        filepath = f'{settings.BASE_DIR}/api/control_plane/yaml/templates/{template_name}'

        with open(filepath, "r") as file1:
            return file1.read()


    @classmethod
    def save_generated_yaml(cls, filename, yaml_text):

        filepath = f'{settings.BASE_DIR}/api/control_plane/yaml/generated/{filename}'

        with open(filepath, "w") as file1:
            return file1.write(yaml_text)
