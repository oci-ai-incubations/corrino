from api.cmd import CorrinoCmd
from api.exceptions import ControlPlaneError
from api.models import Manifest
from api.sdk.k8s_client import KubernetesDao
from utils.utils_yaml import YamlUtil
import logging
logger = logging.getLogger("corrino")

# ------------------------------------------------
# ------------------------------------------------


class KubernetesInterface(object):
    """
    """


    @classmethod
    def deploy_if_needed(cls, cmd: CorrinoCmd, context_key):
        """
        """

        # if a deployment name exists, that signifies a prior deployment.
        # if present, we have nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key):
            cmd.add_log(f'data context / {context_key} / deployed / skipping')
            return

        # generate the manifest

        template_name = cmd.get_template_name(context_key=context_key)
        recipe = cmd.get_recipe()
        internals = cmd.get_internals()

        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe, internals=internals)
        logger.debug(yaml_manifest)

        # persist generated yaml manifests to database and local file system.

        YamlUtil.save_generated_yaml(cmd.get_manifest_audit_filename(context_key=context_key), yaml_manifest)
        manifest = Manifest(uuid=cmd.get_uuid(), yaml=yaml_manifest)
        manifest.save()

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

        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)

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
                    cmd.set_manifest_reference(context_key=context_key, name=name)
                else:
                    logger.warning(f'unexpected k8s object kind / {kind}')

                cmd.log_success(f'{kind} / {name} / commissioned')

        # expecting only one namespace per manifest.  Confirm this.

        if len(namespaces) > 1:
            raise ControlPlaneError(f'unexpected condition / multiple manifest namespaces / {namespaces}')
        else:
            cmd.set_namespace(context_key=context_key, namespace=next(iter(namespaces)))

        return True


    @classmethod
    def is_ready(cls, cmd: CorrinoCmd, context_key):


        # if not deployed, report not ready

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            return False

        if cmd.is_dry_run():
            cmd.add_log('dry_run / skipping k8s get_deployment_status check')
            return True

        manifest_type = cmd.get_manifest_type(context_key=context_key)
        manifest_reference = cmd.get_manifest_reference(context_key=context_key)
        manifest_namespace = cmd.get_namespace(context_key=context_key)

        if 'deployment' == cmd.get_manifest_type(context_key=context_key):

            deployment_status, error = KubernetesDao.get_deployment_status(name=manifest_reference, namespace=manifest_namespace)
            latest_status = deployment_status.status.conditions[0].status
            latest_type = deployment_status.status.conditions[0].type
            cmd.add_log(f'{manifest_type} / {manifest_reference} / status / {latest_type}')
            return 'Available' == latest_type

        elif 'job' == cmd.get_manifest_type(context_key=context_key):

            job = KubernetesDao.get_job_status(name=manifest_reference, namespace=manifest_namespace)
            active = job.status.active
            failed = job.status.failed
            succeeded = job.status.succeeded
            cmd.add_log(f'{manifest_type} / {manifest_reference} / status / active = {active} / failed = {failed} / succeeded = {succeeded}')
            return active

        else:
            raise ControlPlaneError(f'unexpected manifest type / {cmd.get_manifest_type(context_key=context_key)}')

    @classmethod
    def is_completed(cls, cmd: CorrinoCmd, context_key):

        # if not deployed, report not ready

        if cmd.is_manifest_deployed() is False:
            return False

        if cmd.is_dry_run():
            cmd.add_log('dry_run / skipping k8s get_deployment_status check')
            return True

        manifest_type = cmd.get_manifest_type(context_key=context_key)
        manifest_reference = cmd.get_manifest_reference(context_key=context_key)
        manifest_namespace = cmd.get_namespace(context_key=context_key)

        if 'job' == cmd.get_manifest_type(context_key=context_key):

            job = KubernetesDao.get_job_status(name=manifest_reference, namespace=manifest_namespace)
            active = job.status.active
            failed = job.status.failed
            succeeded = job.status.succeeded
            cmd.add_log(f'{manifest_type} / {manifest_reference} / status / succeeded / {succeeded}')
            return succeeded == True

        else:
            raise ControlPlaneError(f'unexpected manifest type / {cmd.get_manifest_type(context_key=context_key)}')


    @classmethod
    def delete_deployment_if_needed(cls, cmd: CorrinoCmd, context_key):

        # if not deployed, nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            return True

        manifest_type = cmd.get_manifest_type(context_key=context_key)
        manifest_reference = cmd.get_manifest_reference(context_key=context_key)
        manifest_namespace = cmd.get_namespace(context_key=context_key)

        status_result, error = KubernetesDao.delete_deployment(name=manifest_reference, namespace=manifest_namespace)

        if error:
            logger.debug(error)
            cmd.log_error(str(error))
            return False

        logger.debug(status_result)
        status = status_result.status

        if 'Success' != status:
            raise ControlPlaneError(f'unable to delete deployment / {status}')

        cmd.set_manifest_deployed(context_key=context_key, is_deployed=False)
        cmd.log_success(f'{manifest_type} / {manifest_reference} / decommissioned')
        return True


