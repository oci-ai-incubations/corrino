from api.cmd import CorrinoCmd
from api.exceptions import ControlPlaneError, ProvisioningError
from api.models import Manifest
from api.sdk.k8s_client import KubernetesDao
from utils import JsonUtil
from utils.utils_yaml import YamlUtil
import logging
from kubernetes.client.rest import ApiException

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
            logger.debug(f'Context / {context_key} / deployed / skipping')
            return

        # generate the manifest

        template_name = cmd.get_template_name(context_key=context_key)
        recipe = cmd.get_recipe()
        internals = cmd.get_internals()

        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe, internals=internals)
        # logger.debug(yaml_manifest)

        # persist generated yaml manifests to database and local file system.

        # yaml_filepath = YamlUtil.save_generated_yaml(cmd.get_manifest_audit_filename(context_key=context_key), yaml_manifest)
        manifest = Manifest(uuid=cmd.get_uuid(), yaml=yaml_manifest)
        manifest.save()

        if cmd.is_dry_run():
            logger.debug('dry_run / skipping manifest apply')
            return True

        # convert manifest to YAML objects.
        # deploy manifest to kubernetes cluster.

        yaml_objects = YamlUtil.load_all_yaml(yaml_manifest)
        result_list, error_list = KubernetesDao.create_from_yaml_objects(yaml_objects=yaml_objects)
        # result_list, error_list = KubernetesDao.create_from_file(yaml_file=yaml_filepath)

        if error_list:
            logger.debug(error_list)
            for error in error_list:
                body = JsonUtil.loads(error.body)
                cmd.log_error(body)
            raise ProvisioningError('unable to deploy recipe')

        # mark manifest within current context as 'deployed' upon success.

        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)

        # namespaces = {}
        resources = []

        logger.debug(result_list)
        for result in result_list:

            cmd.add_context_data(context_key=context_key, data_key='resources', value=resources)

            for k8s_object in result:
                kind =  k8s_object.kind
                metadata = k8s_object.metadata
                name = metadata.name
                namespace = metadata.namespace
                # namespaces[namespace] = namespace
                creation_timestamp = metadata.creation_timestamp

                descriptor = {
                    "kind": kind,
                    "name": name,
                    "namespace": namespace,
                    # "creation_timestamp": str(creation_timestamp)
                }
                resources.append(descriptor)

                # if kind == 'Job' or kind == 'Deployment':
                #     cmd.set_manifest_reference(context_key=context_key, name=name)
                # else:
                #     logger.warning(f' unexpected k8s object kind / {kind}')

                cmd.add_log(f'{kind} / {name} / deployed')

        # expecting only one namespace per manifest.  Confirm this.

        # if len(namespaces) > 1:
        #     raise ControlPlaneError(f'unexpected condition / multiple manifest namespaces / {namespaces}')
        # else:
        #     cmd.set_namespace(context_key=context_key, namespace=next(iter(namespaces)))

        return True


    # @classmethod
    # def is_ready(cls, cmd: CorrinoCmd, context_key):
    #
    #
    #     # if not deployed, report not ready
    #
    #     if cmd.is_manifest_deployed(context_key=context_key) is False:
    #         return False
    #
    #     if cmd.is_dry_run():
    #         cmd.add_log('dry_run / skipping k8s get_deployment_status check')
    #         return True
    #
    #     manifest_type = cmd.get_manifest_type(context_key=context_key)
    #     manifest_reference = cmd.get_manifest_reference(context_key=context_key)
    #     manifest_namespace = cmd.get_namespace(context_key=context_key)
    #
    #     if 'deployment' == cmd.get_manifest_type(context_key=context_key):
    #
    #         deployment_status, error = KubernetesDao.get_deployment_status(name=manifest_reference, namespace=manifest_namespace)
    #         latest_status = deployment_status.status.conditions[0].status
    #         latest_type = deployment_status.status.conditions[0].type
    #         cmd.add_log(f'{manifest_type} / {manifest_reference} / status / {latest_type}')
    #         return 'Available' == latest_type
    #
    #     elif 'job' == cmd.get_manifest_type(context_key=context_key):
    #
    #         job = KubernetesDao.get_job_status(name=manifest_reference, namespace=manifest_namespace)
    #         active = job.status.active
    #         failed = job.status.failed
    #         succeeded = job.status.succeeded
    #         cmd.add_log(f'{manifest_type} / {manifest_reference} / status / active = {active} / failed = {failed} / succeeded = {succeeded}')
    #         return active
    #
    #     else:
    #         raise ControlPlaneError(f'unexpected manifest type / {cmd.get_manifest_type(context_key=context_key)}')

    @classmethod
    def is_healthy(cls, cmd: CorrinoCmd, context_key):


        # if not deployed, report not ready

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            return True

        if cmd.is_dry_run():
            logger.debug('dry_run / skipping is_healthy check')
            return True

        manifest_type = cmd.get_manifest_type(context_key=context_key)
        # manifest_reference = cmd.get_manifest_reference(context_key=context_key)
        # manifest_namespace = cmd.get_namespace(context_key=context_key)

        is_healthy = True
        resources = cmd.get_context_data(context_key=context_key, data_key='resources')

        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')

            try:
                if kind == 'Deployment':

                    status, error = KubernetesDao.get_deployment_status(name=name, namespace=namespace)
                    is_healthy &= cls.evaluate_health(resource, status.status, error)

                elif kind == 'Job':

                    job = KubernetesDao.get_job_status(name=name, namespace=namespace)
                    active = job.status.active
                    failed = job.status.failed
                    succeeded = job.status.succeeded
                    msg = f'{name} / {namespace} / status / active = {active} / failed = {failed} / succeeded = {succeeded}'
                    cmd.add_log(msg)
                    resource['healthy'] = active == True

                elif kind == 'Service':

                    status = KubernetesDao.get_service_status(name=name, namespace=namespace)
                    is_healthy &= cls.evaluate_health(resource, status.status, None)

                elif kind == 'PersistentVolumeClaim':

                    status = KubernetesDao.get_pvc_status(name=name, namespace=namespace)
                    is_healthy &= cls.evaluate_health(resource, status.status, None)

                elif kind == 'Ingress':

                    status = KubernetesDao.get_ingress_status(name=name, namespace=namespace)
                    is_healthy &= cls.evaluate_health(resource, status.status, None)

                else:
                    msg = f'{kind} / {name} / {namespace} / unexpected resource kind'
                    raise ControlPlaneError(msg)

            except ApiException as ae:

                logger.warning(str(ae))
                resource['healthy'] = False
                resource['status'] = f'{ae.status} / {ae.reason} '

        return is_healthy


    @classmethod
    def evaluate_health(cls, resource, status, errors):

        is_healthy = True

        if errors:
            is_healthy = False
            resource['errors'] = errors

        # if conditions are present, only assess the latest one
        if status.conditions:
            condition = status.conditions[0]
            latest_status = condition.status
            latest_type = condition.type
            is_healthy = 'Available' == latest_type
            # is_healthy = 'Available' == latest_type and latest_status == 'True'

            if is_healthy is False:
                resource['status'] = str(condition)
            else:
                resource['status'] = 'nominal'

        resource['healthy'] = is_healthy
        return is_healthy


    @classmethod
    def is_completed(cls, cmd: CorrinoCmd, context_key):

        # if not deployed, report not ready

        if cmd.is_manifest_deployed() is False:
            return False

        if cmd.is_dry_run():
            logger.debug('dry_run / skipping k8s get_deployment_status check')
            return True

        manifest_type = cmd.get_manifest_type(context_key=context_key)
        manifest_reference = cmd.get_manifest_reference(context_key=context_key)
        manifest_namespace = cmd.get_namespace(context_key=context_key)

        if 'job' == cmd.get_manifest_type(context_key=context_key):

            job = KubernetesDao.get_job_status(name=manifest_reference, namespace=manifest_namespace)
            active = job.status.active
            failed = job.status.failed
            succeeded = job.status.succeeded
            logger.debug(f'{manifest_type} / {manifest_reference} / status / succeeded / {succeeded}')
            return succeeded == True

        else:
            raise ControlPlaneError(f'unexpected manifest type / {cmd.get_manifest_type(context_key=context_key)}')


    # @classmethod
    # def delete_deployment_if_needed(cls, cmd: CorrinoCmd, context_key):
    #
    #     # if not deployed, nothing to do here.
    #
    #     if cmd.is_manifest_deployed(context_key=context_key) is False:
    #         return True
    #
    #     manifest_type = cmd.get_manifest_type(context_key=context_key)
    #     manifest_reference = cmd.get_manifest_reference(context_key=context_key)
    #     manifest_namespace = cmd.get_namespace(context_key=context_key)
    #
    #     status_result, error = KubernetesDao.delete_deployment(name=manifest_reference, namespace=manifest_namespace)
    #
    #     if error:
    #         logger.debug(error)
    #         cmd.log_error(str(error))
    #         return False
    #
    #     logger.debug(status_result)
    #     status = status_result.status
    #
    #     if 'Success' != status:
    #         raise ControlPlaneError(f'unable to delete deployment / {status}')
    #
    #     cmd.set_manifest_deployed(context_key=context_key, is_deployed=False)
    #     cmd.log_success(f'{manifest_type} / {manifest_reference} / decommissioned')
    #     return True
    #


    @classmethod
    def delete_deployment_if_needed(cls, cmd: CorrinoCmd, context_key):

        # if not deployed, nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            return True

        # manifest_type = cmd.get_manifest_type(context_key=context_key)
        # manifest_reference = cmd.get_manifest_reference(context_key=context_key)
        # manifest_namespace = cmd.get_namespace(context_key=context_key)

        resources = cmd.get_context_data(context_key=context_key, data_key='resources')

        is_successful = True
        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')

            try:

                if kind == 'Deployment':

                    status_result = KubernetesDao.delete_deployment(name=name, namespace=namespace)
                    logger.debug(status_result)
                    status = status_result.status
                    success = 'Success' != status
                    cls.update_resource(resource, success)
                    is_successful &= success

                elif kind == 'Service':

                    status_result = KubernetesDao.delete_service(name=name, namespace=namespace)
                    logger.debug(status_result)
                    status = status_result.status
                    success = 'Success' != status
                    cls.update_resource(resource, success)
                    is_successful &= success

                elif kind == 'Job':

                    status_result = KubernetesDao.delete_job(name=name, namespace=namespace)
                    logger.debug(status_result)
                    status = status_result.status
                    success = 'Success' != status
                    cls.update_resource(resource, success)
                    is_successful &= success

                elif kind == 'PersistentVolumeClaim':

                    status_result = KubernetesDao.delete_pvc(name=name, namespace=namespace)
                    logger.debug(status_result)
                    status = status_result.status
                    success = 'Success' != status
                    cls.update_resource(resource, success)
                    is_successful &= success

            except ApiException as ae:

                status = ae.status
                if status == 404:
                    cls.update_resource(resource, True)
                    continue

                raise ae

        if is_successful:
            cmd.set_manifest_deployed(context_key=context_key, is_deployed=False)
            # cmd.log_success(f'{manifest_type} / {manifest_reference} / decommissioned')
            return True
        else:
            # cmd.log_error(f'deployment deletion unsuccessful')
            return False


    @classmethod
    def update_resource(cls, resource, is_successful):
        if is_successful:
            resource['status'] = 'deleted'
            resource['healthy'] = None


def has_errors(cmd, error):
    if error:
        logger.debug(error)
        cmd.log_error(str(error))
        return True
    return False