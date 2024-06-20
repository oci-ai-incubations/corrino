from django.template import Context, Template

from utils import Cmd
from utils.utils_yaml import YamlUtil
import logging
import os
logger = logging.getLogger("app")

# ------------------------------------------------
# ------------------------------------------------
# ------------------------------------------------
# ------------------------------------------------


class RecipelHelper(object):

    @classmethod
    def assemble_variables(cls, cmd: Cmd):

        variables = cmd.get_data('recipe')
        recipe_name = variables.get('recipe_name')
        canonical_name = cls.get_canonical_name(recipe_name)

        # the following internal recipe variables
        # are expected by downstream processing logic

        variables['canonical_recipe_name'] = canonical_name
        variables['cleanup_job_name'] = f'{canonical_name}-cleanup'

        variables['input_volume_name'] = f'{canonical_name}-input-volume'
        variables['output_volume_name'] = f'{canonical_name}-output-volume'
        variables['init_container_name'] = f'{canonical_name}-init'
        variables['init_container_command_args'] = 'oci os ns get-metadata'

        return variables

    @classmethod
    def get_recipe_canonical_name(cls, variables: dict):
        recipe_name = variables.get('recipe_name')
        return cls.get_canonical_name(recipe_name)


    @classmethod
    def get_canonical_name(cls, name):
        return name.lower().replace(' ', '-')


    @classmethod
    def remove_whitespace_lines(cls, text):
        return os.linesep.join([s for s in text.splitlines() if s.strip()])


    @classmethod
    def render_yaml(cls, cmd: Cmd, template_name, variables):

        text = YamlUtil.get_yaml_template_contents(template_name=template_name)
        context = Context(variables)
        template = Template(text)
        text = template.render(context)
        return cls.remove_whitespace_lines(text=text)


    @classmethod
    def generate_yaml(cls, cmd: Cmd, template_name, variables):
        return cls.render_yaml(cmd=cmd, variables=variables, template_name=template_name)


    @classmethod
    def generate_inferencing_service_yaml(cls, cmd: Cmd):
        variables = cls.assemble_variables(cmd=cmd)
        return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_inferencing_service_template.yaml')


    @classmethod
    def generate_finetuning_job_yaml(cls, cmd: Cmd):
        variables = cls.assemble_variables(cmd=cmd)
        return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_finetuning_job_template.yaml')


    @classmethod
    def generate_finetuning_cleanup_job_yaml(cls, cmd: Cmd):
        variables = cls.assemble_variables(cmd=cmd)
        return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_cleanup_job_template.yaml')


    @classmethod
    def generate_output_volume_pvc_yaml(cls, cmd: Cmd):
        variables = cls.assemble_variables(cmd=cmd)
        return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_output_volume_pvc_template.yaml')

