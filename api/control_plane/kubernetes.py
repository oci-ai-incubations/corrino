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
            logger.debug(f'{context_key} / already deployed / skipping')
            return True

        # generate the manifest

        template_name = cmd.get_template_name(context_key=context_key)
        recipe = cmd.get_recipe()
        internals = cmd.get_internals()

        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe, internals=internals)
        # logger.debug(yaml_manifest)

        # persist generated yaml manifests to database and local file system.

        YamlUtil.save_generated_yaml(cmd.get_manifest_audit_filename(context_key=context_key), yaml_manifest)
        manifest = Manifest(uuid=cmd.get_uuid(), yaml=yaml_manifest)
        manifest.save()

        if cmd.is_dry_run():
            logger.debug(f'{context_key} / dry run / skipping')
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

        resources = []

        logger.debug(result_list)
        for result in result_list:

            cmd.add_context_data(context_key=context_key, data_key='resources', value=resources)

            for k8s_object in result:
                kind =  k8s_object.kind
                metadata = k8s_object.metadata
                name = metadata.name
                namespace = metadata.namespace
                # creation_timestamp = metadata.creation_timestamp

                descriptor = {
                    "kind": kind,
                    "name": name,
                    "namespace": namespace,
                    # "creation_timestamp": str(creation_timestamp)
                }
                resources.append(descriptor)
                cmd.add_log(f'{kind} / {name} / deployed')

        return True


    @classmethod
    def monitor_deployment_health(cls, cmd: CorrinoCmd, context_key):

        # if not deployed, nothing to do -- return True

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            logger.debug(f'{context_key} / not deployed / skipping')
            return True

        if cmd.is_dry_run():
            logger.debug(f'{context_key} / dry run / skipping')
            return True

        is_healthy = True
        resources = cmd.get_context_data(context_key=context_key, data_key='resources')

        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')

            try:
                if kind == 'Deployment':

                    result, error = KubernetesDao.get_deployment_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_deployment_healthy(resource, result.status, error)

                elif kind == 'Service':

                    result = KubernetesDao.get_service_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_service_healthy(resource, result.status)

                elif kind == 'Job':

                    result = KubernetesDao.get_job_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_job_healthy(resource, result.status)

                elif kind == 'PersistentVolumeClaim':

                    result = KubernetesDao.get_pvc_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_pvc_healthy(resource, result.status)

                elif kind == 'Ingress':

                    result = KubernetesDao.get_ingress_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_ingress_healthy(resource, result.status)

                else:
                    msg = f'{kind} / {name} / {namespace} / unexpected resource kind'
                    raise ControlPlaneError(msg)

            except ApiException as ae:

                logger.warning(str(ae))
                resource['healthy'] = False
                resource['status'] = f'{ae.status} / {ae.reason} '

        return is_healthy


    # @classmethod
    # def is_job_working(cls, cmd: CorrinoCmd, context_key):
    #
    #     # if not deployed, report not ready
    #
    #     if cmd.is_manifest_deployed(context_key=context_key) is False:
    #         raise ControlPlaneError(f'monitor_deployment_health:  manifest should be deployed already')
    #
    #     if cmd.is_dry_run():
    #         logger.debug('dry_run / skipping ')
    #         return True
    #
    #     resources = cmd.get_context_data(context_key=context_key, data_key='resources')
    #
    #     for resource in resources:
    #         kind = resource.get('kind')
    #         name = resource.get('name')
    #         namespace = resource.get('namespace')
    #
    #         try:
    #             if kind == 'Job':
    #
    #                 result = KubernetesDao.get_job_status(name=name, namespace=namespace)
    #                 return cls.is_job_completed(resource, result.status) is False
    #
    #         except ApiException as ae:
    #
    #             logger.warning(str(ae))
    #             resource['status'] = f'{ae.status} / {ae.reason} '
    #
    #     return False


    @classmethod
    def is_deployment_healthy(cls, resource, status, errors):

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

            if is_healthy is False:
                resource['status'] = str(condition)
            else:
                resource['status'] = 'nominal'

        resource['healthy'] = is_healthy
        return is_healthy

    # @classmethod
    # def is_resource_healthy(cls, resource, status, errors):
    #
    #     monitor_deployment_health = True
    #
    #     if errors:
    #         monitor_deployment_health = False
    #         resource['errors'] = errors
    #
    #     # if conditions are present, only assess the latest one
    #     if status.conditions:
    #         condition = status.conditions[0]
    #         latest_status = condition.status
    #         latest_type = condition.type
    #         monitor_deployment_health = 'Available' == latest_type
    #         # monitor_deployment_health = 'Available' == latest_type and latest_status == 'True'
    #
    #         if monitor_deployment_health is False:
    #             resource['status'] = str(condition)
    #         else:
    #             resource['status'] = 'nominal'
    #
    #     resource['healthy'] = monitor_deployment_health
    #     return monitor_deployment_health


    @classmethod
    def is_service_healthy(cls, resource, status):

        is_healthy = True

        # if conditions are present, only assess the latest one
        if status.conditions:
            condition = status.conditions[0]
            latest_status = condition.status
            latest_type = condition.type
            is_healthy = 'Available' == latest_type
            # monitor_deployment_health = 'Available' == latest_type and latest_status == 'True'

            if is_healthy is False:
                resource['status'] = str(condition)
            else:
                resource['status'] = 'nominal'

        resource['healthy'] = is_healthy
        return is_healthy


    @classmethod
    def is_pvc_healthy(cls, resource, status):

        is_healthy = True

        # if conditions are present, only assess the latest one
        if status.conditions:
            condition = status.conditions[0]
            latest_status = condition.status
            latest_type = condition.type
            is_healthy = 'Available' == latest_type
            # monitor_deployment_health = 'Available' == latest_type and latest_status == 'True'

            if is_healthy is False:
                resource['status'] = str(condition)
            else:
                resource['status'] = 'nominal'

        resource['healthy'] = is_healthy
        return is_healthy


    @classmethod
    def is_ingress_healthy(cls, resource, status):

        is_healthy = True

        # if conditions are present, only assess the latest one
        if status.conditions:
            condition = status.conditions[0]
            latest_status = condition.status
            latest_type = condition.type
            is_healthy = 'Available' == latest_type
            # monitor_deployment_health = 'Available' == latest_type and latest_status == 'True'

            if is_healthy is False:
                resource['status'] = str(condition)
            else:
                resource['status'] = 'nominal'

        resource['healthy'] = is_healthy
        return is_healthy


    @classmethod
    def is_job_healthy(cls, resource, status):

        resource['is_active'] = status.active
        resource['is_failed'] = status.failed
        resource['is_succeeded'] = status.succeeded
        resource['is_terminating'] = status.terminating
        resource['conditions'] = list()

        if status.conditions:
            for condition in status.conditions:
                cond_descriptor = {
                    'type' : condition.type,
                    'msg' : condition.message,
                    'reason' : condition.reason,
                }
                resource['conditions'].append(cond_descriptor)

        resource['healthy'] = status.failed is None or status.failed == False
        return resource['healthy']


    @classmethod
    def is_job_completed(cls, cmd: CorrinoCmd, context_key):

        # if not deployed, nothing to do -- return True

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            logger.debug(f'{context_key} not deployed / skipping')
            return True

        if cmd.is_dry_run():
            logger.debug(f'{context_key} / dry_run / skipping')
            return True

        resources = cmd.get_context_data(context_key=context_key, data_key='resources')
        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')

            try:
                if kind == 'Job':

                    job = KubernetesDao.get_job_status(name=name, namespace=namespace)
                    succeeded = job.status.succeeded
                    logger.debug(f'{name} / status / succeeded / {succeeded}')
                    return succeeded == True

            except ApiException as ae:

                logger.warning(str(ae))
                resource['status'] = f'{ae.status} / {ae.reason} '

        raise ControlPlaneError(f'No job was found in resources / {resources}')


    @classmethod
    def delete_deployment_if_needed(cls, cmd: CorrinoCmd, context_key):

        # if not deployed, nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            return True

        resources = cmd.get_context_data(context_key=context_key, data_key='resources')

        is_successful = True
        for resource in resources:
            kind = resource.get('kind')
            name = resource.get('name')
            namespace = resource.get('namespace')

            try:

                if kind == 'Deployment':

                    status_result = KubernetesDao.delete_deployment(name=name, namespace=namespace)
                    # logger.debug(status_result)
                    # status = status_result.status
                    # success = 'Success' != status
                    # cls.mark_resource_deleted(cmd, kind, name, resource, success)
                    # is_successful &= success

                elif kind == 'Service':

                    status_result = KubernetesDao.delete_service(name=name, namespace=namespace)
                    # logger.debug(status_result)
                    # status = status_result.status
                    # success = 'Success' != status
                    # cls.mark_resource_deleted(cmd, kind, name, resource, success)
                    # is_successful &= success

                elif kind == 'Job':

                    status_result = KubernetesDao.delete_job(name=name, namespace=namespace)
                    # logger.debug(status_result)
                    # status = status_result.status
                    # success = 'Success' != status
                    # cls.mark_resource_deleted(cmd, kind, name, resource, success)
                    # is_successful &= success

                elif kind == 'PersistentVolumeClaim':

                    status_result = KubernetesDao.delete_pvc(name=name, namespace=namespace)
                    # logger.debug(status_result)
                    # status = status_result.status
                    # success = 'Success' != status
                    # cls.mark_resource_deleted(cmd, kind, name, resource, success)
                    # is_successful &= success

                else:
                    raise ControlPlaneError(f'{kind} / {name} / unexpected kind')

                logger.debug(status_result)
                status = status_result.status
                success = 'Success' != status
                cls.mark_resource_deleted(cmd, kind, name, resource, success)
                is_successful &= success

            except ApiException as ae:

                status = ae.status
                if status == 404:
                    cls.mark_resource_deleted(cmd, kind, name, resource, True)
                    continue

                raise ae

        if is_successful:
            cmd.set_manifest_deployed(context_key=context_key, is_deployed=False)
            return True

        return False


    @classmethod
    def mark_resource_deleted(cls, cmd, kind, name, resource, is_successful):
        if is_successful:
            resource['status'] = 'deleted'
            resource['healthy'] = None
            cmd.add_log(f'{kind} / {name} / successfully deleted')
        else:
            cmd.add_log(f'{kind} / {name} / deletion pending')


def has_errors(cmd, error):
    if error:
        logger.debug(error)
        cmd.log_error(str(error))
        return True
    return False