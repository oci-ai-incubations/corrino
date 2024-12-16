from django.conf import settings
from kubernetes import utils
import logging

from api.control_plane.sentinel import control_plane_sentinel
from api.sdk.k8s_client import get_k8s_client, get_k8s_apps_api, get_k8s_core_api, get_k8s_networking_api, \
    get_k8s_batch_api, get_k8s_version_api

logger = logging.getLogger("sdk")


class KubernetesDao(object):

    # ---------------------------------
    #  Cluster Methods
    # ---------------------------------

    kubernetes_version = None

    @classmethod
    @control_plane_sentinel(label='get_kubernetes_version')
    def get_kubernetes_version(cls):
        if cls.kubernetes_version is None:
            cls.kubernetes_version = get_k8s_version_api().get_code().git_version
            logger.info(f'cluster kubernetes_version / {cls.kubernetes_version}')

        return cls.kubernetes_version

    # ---------------------------------
    #  Deployment Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_deployment')
    def get_deployment(cls, name, namespace):
        result = get_k8s_apps_api().read_namespaced_deployment(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label='get_deployment_status')
    def get_deployment_status(cls, name, namespace) -> tuple:

        try:
            result = get_k8s_apps_api().read_namespaced_deployment_status(name=name, namespace=namespace)
            return result, None

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error


    # ---------------------------------
    #  Service Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_service_list_all')
    def get_service_list_all(cls):
        ret = get_k8s_core_api().list_service_for_all_namespaces(watch=False)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_service')
    def get_service(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_service(name=name, namespace=namespace)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_service_status')
    def get_service_status(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_service_status(name=name, namespace=namespace)
        return ret


    # ---------------------------------
    #  Job Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_job_status')
    def get_job_status(cls, name, namespace):

        result = get_k8s_batch_api().read_namespaced_job_status(name=name, namespace=namespace)
        return result


    # ---------------------------------
    #  Configmap Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_config_map_list_all')
    def get_config_map_list_all(cls):
        ret = get_k8s_core_api().list_config_map_for_all_namespaces(watch=False)
        return ret.items


    @classmethod
    @control_plane_sentinel(label='get_config_map_list')
    def get_config_map_list(cls, namespace):
        ret = get_k8s_core_api().list_namespaced_config_map(namespace=namespace)
        return ret.items


    # ---------------------------------
    #  Node Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_node')
    def get_node(cls, name):
        ret = get_k8s_core_api().read_node(name=name)
        return ret.items


    @classmethod
    @control_plane_sentinel(label='get_node_status')
    def get_node_status(cls, name):
        ret = get_k8s_core_api().read_node_status(name=name)
        return ret


    # ---------------------------------
    # Pod Methods
    # ---------------------------------


    @classmethod
    @control_plane_sentinel(label='get_pod_list_all')
    def get_pod_list_all(cls):
        ret = get_k8s_core_api().list_pod_for_all_namespaces(watch=False)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_pod_list_by_label_selector')
    def get_pod_list_by_label_selector(cls, namespace, label_selector):
        ret = get_k8s_core_api().list_namespaced_pod(namespace=namespace, label_selector=label_selector)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_pod')
    def get_pod(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_pod(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_pod_log')
    def get_pod_log(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_pod_log(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_pod_status')
    def get_pod_status(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_pod_status(name=name, namespace=namespace)
        return ret



    # ---------------------------------
    # PVC Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_pvc')
    def get_pvc(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_persistent_volume_claim(name=name, namespace=namespace)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_pvc_status')
    def get_pvc_status(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_persistent_volume_claim_status(name=name, namespace=namespace)
        return ret

    # ---------------------------------
    # Ingress Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_ingress')
    def get_ingress(cls, name, namespace):
        ret = get_k8s_networking_api().read_namespaced_ingress(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_ingress_status')
    def get_ingress_status(cls, name, namespace):
        ret = get_k8s_networking_api().read_namespaced_ingress_status(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_ingress_list_all')
    def get_ingress_list_all(cls):
        ret = get_k8s_networking_api().list_ingress_for_all_namespaces()
        return ret.items

    # --------------------------------
    # Create Methods
    # --------------------------------

    @classmethod
    @control_plane_sentinel(label='create_from_yaml_objects')
    def create_from_yaml_objects(cls, yaml_objects) -> tuple:

        try:
            result = utils.create_from_yaml(k8s_client=get_k8s_client(),yaml_objects=yaml_objects,verbose=True)
            return result, None

        # except ScannerError as se:
        #     # These errors are yaml format problems
        #     logger.exception(se)
        #     raise se

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error


    @classmethod
    @control_plane_sentinel(label='create_from_file')
    def create_from_file(cls, yaml_file):
        try:
            result = utils.create_from_yaml(get_k8s_client(),yaml_file,verbose=True)
            return result, None

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error



    @classmethod
    @control_plane_sentinel(label='create_from_directory')
    def create_from_directory(cls, yaml_dir):
        result = utils.create_from_directory(get_k8s_client(), yaml_dir, verbose=True)
        return result


    @classmethod
    @control_plane_sentinel(label='create_node')
    def create_node(cls, body):
        result = get_k8s_core_api().create_node(body=body)
        return result


    @classmethod
    @control_plane_sentinel(label='create_namespace')
    def create_namespace(cls, body):
        result = get_k8s_core_api().create_namespace(body=body)
        return result

    # --------------------------------
    # Delete Methods
    # --------------------------------

    @classmethod
    @control_plane_sentinel(label='delete_service')
    def delete_service(cls, name, namespace):
        result = get_k8s_core_api().delete_namespaced_service(name=name, namespace=namespace)
        return result


    @classmethod
    @control_plane_sentinel(label='delete_job')
    def delete_job(cls, name, namespace):
        result = get_k8s_batch_api().delete_namespaced_job(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label='delete_pvc')
    def delete_pvc(cls, name, namespace):
        result = get_k8s_core_api().delete_namespaced_persistent_volume_claim(name=name, namespace=namespace)
        return result


    @classmethod
    @control_plane_sentinel(label='delete_pod')
    def delete_pod(cls, name, namespace):
        result = get_k8s_core_api().delete_namespaced_pod(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label='delete_deployment')
    def delete_deployment(cls, name, namespace):
        result = get_k8s_apps_api().delete_namespaced_deployment(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label='delete_ingress')
    def delete_ingress(cls, name, namespace):
        result = get_k8s_networking_api().delete_namespaced_ingress(name=name, namespace=namespace)
        return result

