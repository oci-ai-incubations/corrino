# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import re

from utils.utils_json import JsonUtil


class PromptUtil:
    # @classmethod
    # def make_json_substitutions(cls, cmd, prompt_template):
    #     """
    #     Assumption: the keys to replace in templates are expressed within the template
    #     content in the form of '{key}'
    #     """
    #
    #     content = prompt_template
    #     # content = cmd.get_step_file_contents('prompt_template')
    #     parts = re.split('<|>' ,string=content)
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

    # @classmethod
    # def make_content_substitutions(cls, cmd, prompt_template):
    #     """
    #     Assumption: the keys to replace in templates are expressed within the template
    #     content in the form of '{key}'
    #     """
    #
    #     content = prompt_template
    #     # content = cmd.get_step_file_contents('prompt_template')
    #     parts = re.split('{|}' ,string=content)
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

    @classmethod
    def make_content_substitutions_directly(cls, prompt_template, prompt_data):
        """
        Assumption: the keys to replace in templates are expressed within the template
        content in the form of '{key}'
        """

        content = prompt_template
        parts = re.split("{|}", string=content)

        for index, part in enumerate(parts):
            part = part.strip()

            if len(part) == 0 or " " in part:
                continue

            substitution = prompt_data.get(part)
            if substitution:
                if isinstance(substitution, dict | list):
                    substitution = JsonUtil.dumps(substitution)

                parts[index] = substitution

        assembly = "".join(parts)

        # JSON does not handle linebreaks in r-values
        return " ".join(assembly.splitlines())
