from django.template import Context, Template

from api.handlers.handler_exceptions import ControlPlaneError
from api.sdk.k8s_client import KubernetesDao
from utils import Cmd
from utils.utils_json import DictUtil
from utils.utils_yaml import YamlUtil
import logging
import os
logger = logging.getLogger("app")

# ------------------------------------------------
# ------------------------------------------------


class RecipeInferencingServiceHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__}')

        """
       CP entry point.
        """

        try:
            cls.deploy_service_if_needed(cmd)
            return cls.is_service_deployment_ready(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex

    @classmethod
    def deploy_service_if_needed(cls, cmd: Cmd):
        """
        """

        deployment_name = cmd.get_data('k8s_deployment_name')

        # if a deployment name exists, that signifies a prior deployment.
        # if present, we have nothing to do here.

        if deployment_name is not None:
            cmd.add_log(f'Deployment / {deployment_name} / exists, continuing')
            return

        # generate the manifest

        recipe = cmd.get_data("recipe")
        template_name = recipe.get("k8s_template_name")
        template_name = template_name if template_name else 'recipe_inferencing_service_template.yaml'

        namespace = recipe.get("k8s_namespace")
        namespace = namespace if namespace else 'default'

        variables = RecipeYamlHelper.assemble_variables(cmd=cmd)
        yaml_manifest = RecipeYamlHelper.generate_yaml(cmd=cmd, template_name=template_name, variables=variables)

        logger.debug(yaml_manifest)

        # TODO: save every yaml manifest to persistent storage (object storage or the database).
        # FIXME: currently saving in a non-durable place for development.

        archive_filename =  f'recipe.journal.{cmd.get_key()}.yaml'
        YamlUtil.save_generated_yaml(archive_filename, yaml_manifest)

        yaml_objects = YamlUtil.load_all_yaml(yaml_manifest)
        success, result_list = KubernetesDao.create_from_yaml_objects(yaml_objects=yaml_objects)
        logger.debug(result_list)

        if not success:

            for error in result_list:
                message = str(error)
                cmd.log_error(message)
            return False

        for result in result_list:

            for k8s_object in result:
                kind =  k8s_object.kind
                metadata = k8s_object.metadata
                name = metadata.name
                namespace = metadata.namespace
                cmd.log_success(f'{kind} / {name} / commissioned')

        cmd.add_data('k8s_deployment_name', variables.get('canonical_recipe_name'))
        cmd.add_data('k8s_namespace', namespace)

        return True



    @classmethod
    def is_service_deployment_ready(cls, cmd: Cmd):

        deployment_name = cmd.get_data('k8s_deployment_name')
        namespace = cmd.get_data('k8s_namespace')

        if deployment_name is None:
            return False

        k8s_deployment = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
        latest_status = k8s_deployment.status.conditions[0].status
        latest_type = k8s_deployment.status.conditions[0].type
        cmd.add_log(f'Deployment / readiness / {deployment_name} / status / {latest_type}')

        return 'Available' == latest_type


# ------------------------------------------------
# ------------------------------------------------


class RecipeFinetuningJobHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')

        """
       CP entry point.
        """

        try:
            cls.deploy_job_if_needed(cmd)
            return cls.is_job_completed(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def deploy_job_if_needed(cls, cmd: Cmd):
        """
        """

        deployment_name = cmd.get_data('recipe_job_deployment_name')
        namespace = cmd.get_data('recipe_namespace')

        # if a deployment name exists, that signifies a prior deployment.
        # if present, nothing to do here.

        if deployment_name is not None:
            return

        yaml_manifest = RecipeYamlHelper.generate_finetuning_job_yaml(cmd=cmd)
        logger.debug(yaml_manifest)

        # TODO: save every yaml manifest to object storage or the database for sanity / compliance / debugging

        response = KubernetesDao.create_from_yaml_objects(yaml_objects=[yaml_manifest])
        deployment_name = response.deployment_name

        cmd.add_data('recipe_job_deployment_name', deployment_name)
        cmd.add_data('recipe_namespace', namespace)


    @classmethod
    def is_job_running(cls, cmd: Cmd):
        deployment_name = cmd.get_data('recipe_job_deployment_name')
        namespace = cmd.get_data('recipe_namespace')

        if deployment_name is None:
            return False

        k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
        return k8s_deployment_status.status == 'running'


    @classmethod
    def is_job_completed(cls, cmd: Cmd):
        deployment_name = cmd.get_data('recipe_job_deployment_name')
        namespace = cmd.get_data('recipe_namespace')

        if deployment_name is None:
            return False

        k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
        return k8s_deployment_status.status == 'completed'


# ------------------------------------------------
# ------------------------------------------------


class RecipeFinetuningCleanupJobHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        """
       CP entry point.
        """

        cmd.add_log(f'{cls.__name__} /')

        try:
            if RecipeFinetuningJobHandler.is_job_running(cmd):
                return

            cls.deploy_cleanup_job_if_needed(cmd)
            return cls.is_cleanup_job_deployment_completed(cmd)


        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def is_cleanup_job_running(cls, cmd: Cmd):
        """
        """

        deployment_name = cmd.get_data('cleanup_job_deployment_name')
        namespace = cmd.get_data('recipe_namespace')

        if deployment_name is None:
            return False

        k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
        return k8s_deployment_status.status == 'running'


    @classmethod
    def deploy_cleanup_job_if_needed(cls, cmd: Cmd):
        """
        """

        # if the primary job has completed, there may be an output PVC we need to capture to object storage.
        # if so, deploy the output capture job, and wait for it

        deployment_name = cmd.get_data('cleanup_job_deployment_name')
        namespace = cmd.get_data('recipe_namespace')

        # if a deployment name exists, that signifies a prior deployment.
        # if present, nothing to do here.

        if deployment_name is not None:
            return

        yaml_manifest = RecipeYamlHelper.generate_finetuning_cleanup_job_yaml(cmd=cmd)
        logger.debug(yaml_manifest)

        # TODO: save every yaml manifest to object storage or the database for sanity / compliance / debugging

        response = KubernetesDao.create_from_yaml_objects(yaml_objects=[yaml_manifest])
        deployment_name = response.deployment_name

        cmd.add_data('cleanup_job_deployment_name', deployment_name)
        cmd.add_data('recipe_namespace', namespace)


    @classmethod
    def is_cleanup_job_deployment_completed(cls, cmd: Cmd):
        """
        """

        deployment_name = cmd.get_data('cleanup_job_deployment_name')
        namespace = cmd.get_data('recipe_namespace')

        if deployment_name is None:
            return False

        k8s_deployment_status = KubernetesDao.get_deployment_status(name=deployment_name, namespace=namespace)
        return k8s_deployment_status.status == 'completed'


# ------------------------------------------------
# ------------------------------------------------


class RecipeDecommissionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        """
       CP entry point.
        """

        cmd.add_log(f'{cls.__name__}')

        try:
            cls.delete_deployment_if_needed(cmd)
            return cls.is_deployment_active(cmd)

        except Exception as ex:
            cmd.log_error(str(ex))
            raise ex


    @classmethod
    def delete_deployment_if_needed(cls, cmd: Cmd):

        deployment_name = cmd.get_data('k8s_deployment_name')
        namespace = cmd.get_data('k8s_namespace')

        # if a deployment name exists, that signifies a prior deployment.
        # if not present, nothing to do here.

        if deployment_name is None:
            return True

        success, status_result = KubernetesDao.delete_deployment(name=deployment_name, namespace=namespace)
        logger.debug(status_result)

        if not success:
            cmd.log_error(str(status_result))
            return False

        status = status_result.status
        if 'Success' != status:
            raise ControlPlaneError(f'unable to delete deployment / {status}')

        cmd.log_success(f'Deployment Deletion / {deployment_name} / decommissioned')
        cmd.del_data('k8s_deployment_name')
        cmd.del_data('k8s_namespace')
        return True



    @classmethod
    def is_deployment_active(cls, cmd: Cmd):

        deployment_name = cmd.get_data('k8s_deployment_name')
        namespace = cmd.get_data('k8s_namespace')

        if deployment_name is None:
            return False

        success, status_result = KubernetesDao.delete_deployment(name=deployment_name, namespace=namespace)
        logger.debug(status_result)

        if not success:
            cmd.log_error(str(status_result))
            return True

        cmd.add_log(f'Deployment / status check / {deployment_name} / not active')
        return False



# ------------------------------------------------
# ------------------------------------------------


class RecipeYamlHelper(object):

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


    # @classmethod
    # def generate_inferencing_service_yaml(cls, cmd: Cmd):
    #     variables = cls.assemble_variables(cmd=cmd)
    #     return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_inferencing_service_template.yaml')
    #
    #
    # @classmethod
    # def generate_finetuning_job_yaml(cls, cmd: Cmd):
    #     variables = cls.assemble_variables(cmd=cmd)
    #     return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_finetuning_job_template.yaml')
    #
    #
    # @classmethod
    # def generate_finetuning_cleanup_job_yaml(cls, cmd: Cmd):
    #     variables = cls.assemble_variables(cmd=cmd)
    #     return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_cleanup_job_template.yaml')
    #
    #
    # @classmethod
    # def generate_output_volume_pvc_yaml(cls, cmd: Cmd):
    #     variables = cls.assemble_variables(cmd=cmd)
    #     return cls.render_yaml(cmd=cmd, variables=variables, template_name='recipe_output_volume_pvc_template.yaml')
    #
