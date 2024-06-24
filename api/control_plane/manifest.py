from api.control_plane.recipe import RecipeUtil
from api.handlers.handler_exceptions import ControlPlaneError
from api.sdk.k8s_client import KubernetesDao
from utils import Cmd
from utils.utils_json import DictUtil
from utils.utils_yaml import YamlUtil
import logging
logger = logging.getLogger("app")

# ------------------------------------------------
# ------------------------------------------------

class CorrinoCmd(Cmd):

    def __init__(self, context:str, dry_run = False, **kwargs):

        super().__init__(**kwargs)
        self.context = context
        self.dry_run = dry_run
        self.template_variables = {}

    def get_canonical_name(self) -> str:
        return self.get_data('canonical_name')

    def set_canonical_name(self, name):
        self.add_data('canonical_name', name)


    def get_context(self):
        return self.context

    def set_context(self, context):
        self.context = context

    def get_context_object(self):
        context_object = self.get_data(self.context)
        if context_object is not None:
            return context_object

        self.add_data(self.context, {})
        return self.get_context_object()


    def get_manifest_reference(self) -> str:
        return self.get_context_object().get('reference')

    def set_manifest_reference(self, name):
        self.get_context_object()['reference'] = name


    def get_manifest_name(self) -> str:
        return self.get_context_object().get('manifest_name')

    def set_manifest_name(self, name):
        self.get_context_object()['manifest_name'] = name


    def add_context_data(self, key, data):
        self.get_context_object()[key] = data

    def get_context_data(self, key):
        return self.get_context_object().get(key)




    def is_manifest_deployed(self) -> bool:
        # key = f'{self.context}.manifest_deployed'
        # return self.get_data(key, default=False)
        return bool(self.get_context_object().get('manifest_deployed'))


    def set_manifest_deployed(self, is_deployed: bool):
        # key = f'{self.context}.manifest_deployed'
        # self.add_data(key, is_deployed)
        self.get_context_object()['manifest_deployed'] = is_deployed


    def get_manifest_type(self) -> str:
        return self.get_context_object().get('manifest_type')


    def set_manifest_type(self, type_name):
        self.get_context_object()['manifest_type'] = type_name


    def get_namespace(self):
        return self.get_context_object().get('namespace')

    def set_namespace(self, namespace):
        self.get_context_object()['namespace'] = namespace


    def get_template_name(self):
        return self.get_context_object().get('template_name')

    def set_template_name(self, name):
        self.get_context_object()['template_name'] = name


    def get_manifest_audit_filename(self):
        filename = f'{self.get_canonical_name()}.{self.get_context()}.{self.get_key()}.yaml'
        return filename


    def set_recipe(self, recipe: dict):
        self.add_data('recipe', recipe)

    def get_recipe(self):
        return self.get_data('recipe')


    def get_template_variables(self):

        variables = self.template_variables
        canonical_name = self.get_canonical_name()
        variables['canonical_name'] = canonical_name
        variables['recipe_job_name'] = f'{canonical_name}-job'
        variables['recipe_service_name'] = f'{canonical_name}-svc'
        variables['cleanup_job_name'] = f'{canonical_name}-cleanup-job'
        variables['input_volume_name'] = f'{canonical_name}-input-pvc'
        variables['output_volume_name'] = f'{canonical_name}-output-pvc'
        variables['init_container_name'] = f'{canonical_name}-init'
        return variables


    def set_template_variable(self, key, value):
        self.template_variables[key] = value

    def add_object_to_template_variables(self, obj:dict):
        self.template_variables = DictUtil.merge_dictionaries(self.template_variables, obj)

    def add_recipe_to_template_variables(self):
        variables = self.get_data('recipe')
        self.add_object_to_template_variables(variables)

    def is_dry_run(self):
        return self.dry_run


# class K8sManifestHandler(object):
#     """
#     """
#
#     @classmethod
#     def handle_step(cls, cmd: CorrinoCmd):
#         cmd.add_log(f'{cls.__name__}')
#
#         """
#         CP entry point.
#         """
#
#         try:
#             K8sManifestInterface.deploy_if_needed(cmd=cmd)
#             return K8sManifestInterface.is_ready(cmd=cmd)
#
#         except Exception as ex:
#             cmd.log_error(str(ex))
#             raise ex
#



class K8sManifestInterface(object):
    """
    """


    @classmethod
    def deploy_if_needed(cls, cmd: CorrinoCmd):
        """
        """

        # if a deployment name exists, that signifies a prior deployment.
        # if present, we have nothing to do here.

        if cmd.is_manifest_deployed():
            cmd.add_log(f'{cmd.get_manifest_name()} / deployed / skipping')
            return

        # generate the manifest

        template_name = cmd.get_template_name()
        variables = cmd.get_template_variables()

        # yaml_manifest = RecipeUtil.generate_yaml(cmd=cmd, template_name=template_name, variables=variables)
        yaml_manifest = RecipeUtil.render_yaml(cmd=cmd, template_name=template_name, variables=variables)
        logger.debug(yaml_manifest)

        YamlUtil.save_generated_yaml(cmd.get_manifest_audit_filename(), yaml_manifest)

        if cmd.is_dry_run():
            cmd.add_log('dry_run / skipping manifest apply')
            return True

        # convert manifest to YAML objects.
        # deploy manifest to kubernetes cluster.

        yaml_objects = YamlUtil.load_all_yaml(yaml_manifest)
        result_list, error_list = KubernetesDao.create_from_yaml_objects(yaml_objects=yaml_objects)

        if error_list:
            logger.debug(error_list)

            for error in error_list:
                message = str(error)
                cmd.log_error(message)
            return False

        # mark manifest within current context as 'deployed' upon success.

        cmd.set_manifest_deployed(True)

        namespaces = {}

        logger.debug(result_list)
        for result in result_list:

            for k8s_object in result:
                kind =  k8s_object.kind
                metadata = k8s_object.metadata
                name = metadata.name
                namespace = metadata.namespace
                namespaces[namespace] = namespace

                if kind == 'Job' or kind == 'Deployment':
                    cmd.set_manifest_reference(name)

                cmd.log_success(f'{kind} / {name} / commissioned')

        # expecting only one namespace per manifest.  Confirm this.

        if len(namespaces) > 1:
            raise ControlPlaneError(f'unexpected condition / multiple manifest namespaces / {namespaces}')
        else:
            cmd.set_namespace(next(iter(namespaces)))

        return True


    @classmethod
    def is_ready(cls, cmd: CorrinoCmd):


        # if not deployed, report not ready

        if cmd.is_manifest_deployed() is False:
            return False

        if cmd.is_dry_run():
            cmd.add_log('dry_run / skipping k8s get_deployment_status check')
            return True

        manifest_type = cmd.get_manifest_type()
        manifest_reference = cmd.get_manifest_reference()
        manifest_namespace = cmd.get_namespace()

        if 'deployment' == cmd.get_manifest_type():

            deployment_status, error = KubernetesDao.get_deployment_status(name=manifest_reference, namespace=manifest_namespace)
            latest_status = deployment_status.status.conditions[0].status
            latest_type = deployment_status.status.conditions[0].type
            cmd.add_log(f'{manifest_type} / {manifest_reference} / status / {latest_type}')
            return 'Available' == latest_type

        elif 'job' == cmd.get_manifest_type():

            job = KubernetesDao.get_job_status(name=manifest_reference, namespace=manifest_namespace)
            active = job.status.active
            failed = job.status.failed
            succeeded = job.status.succeeded
            cmd.add_log(f'{manifest_type} / {manifest_reference} / status / active = {active} / failed = {failed} / succeeded = {succeeded}')
            return active

        else:
            raise ControlPlaneError(f'unexpected manifest type / {cmd.get_manifest_type()}')

    @classmethod
    def is_completed(cls, cmd: CorrinoCmd):

        # if not deployed, report not ready

        if cmd.is_manifest_deployed() is False:
            return False

        if cmd.is_dry_run():
            cmd.add_log('dry_run / skipping k8s get_deployment_status check')
            return True

        manifest_type = cmd.get_manifest_type()
        manifest_reference = cmd.get_manifest_reference()
        manifest_namespace = cmd.get_namespace()

        if 'job' == cmd.get_manifest_type():

            job = KubernetesDao.get_job_status(name=manifest_reference, namespace=manifest_namespace)
            active = job.status.active
            failed = job.status.failed
            succeeded = job.status.succeeded
            cmd.add_log(f'{manifest_type} / {manifest_reference} / status / succeeded / {succeeded}')
            return succeeded == True

        else:
            raise ControlPlaneError(f'unexpected manifest type / {cmd.get_manifest_type()}')


    @classmethod
    def delete_deployment_if_needed(cls, cmd: CorrinoCmd):

        # if not deployed, nothing to do here.

        if cmd.is_manifest_deployed() is False:
            return True

        manifest_type = cmd.get_manifest_type()
        manifest_reference = cmd.get_manifest_reference()
        manifest_namespace = cmd.get_namespace()

        status_result, error = KubernetesDao.delete_deployment(name=manifest_reference, namespace=manifest_namespace)

        if error:
            logger.debug(error)
            cmd.log_error(str(error))
            return False

        logger.debug(status_result)
        status = status_result.status

        if 'Success' != status:
            raise ControlPlaneError(f'unable to delete deployment / {status}')

        cmd.set_manifest_deployed(False)
        cmd.log_success(f'{manifest_type} / {manifest_reference} / decommissioned')
        return True



    # @classmethod
    # def is_deployment_available(cls, cmd: CorrinoCmd):
    #
    #     # if not deployed, report not available.
    #
    #     if cmd.is_manifest_deployed() is False:
    #         return False
    #
    #     manifest_type = cmd.get_manifest_type()
    #     manifest_name = cmd.get_manifest_name()
    #     manifest_namespace = cmd.get_namespace()
    #
    #     deployment, error = KubernetesDao.get_deployment_status(name=manifest_name, namespace=manifest_namespace)
    #
    #     if error:
    #         logger.debug(error)
    #         if error.reason == 'Not found':
    #             return False
    #         else:
    #             raise ControlPlaneError(f'unable to check deployment status / confirm availability')
    #
    #     logger.debug(deployment)
    #     status = deployment.status.conditions[0].type
    #
    #     cmd.add_log(f'{manifest_type} / {manifest_name} / status / {status}')
    #     return 'Available' == status


