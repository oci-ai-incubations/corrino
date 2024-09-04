from django.conf import settings
from kubernetes import client, config, utils
import logging

from yaml._yaml import ScannerError

logger = logging.getLogger("corrino")

# developer mode supports calls from your local running Django with cluster accessible via kubectl.
# in-cluster mode requires the Kubernetes ClusterRole otherwise 403 not authorized is thrown.

if settings.DEVELOPER_MODE:
    config.load_kube_config()
else:
    config.load_incluster_config()

k8s_client = client.ApiClient()
k8s_core_api = client.CoreV1Api(api_client=k8s_client)
k8s_apps_api = client.AppsV1Api(api_client=k8s_client)
k8s_batch_api = client.BatchV1Api(api_client=k8s_client)
k8s_networking_api = client.NetworkingV1Api(api_client=k8s_client)

# --------------------------------
# Get Methods
# --------------------------------


class KubernetesDao(object):



    # ---------------------------------
    #  Deployment Methods
    # ---------------------------------

    @classmethod
    def get_deployment(cls, name, namespace):
        result = k8s_apps_api.read_namespaced_deployment(name=name, namespace=namespace)
        return result

    @classmethod
    def get_deployment_status(cls, name, namespace) -> tuple:

        try:
            result = k8s_apps_api.read_namespaced_deployment_status(name=name, namespace=namespace)
            return result, None

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error


    # ---------------------------------
    #  Service Methods
    # ---------------------------------

    @classmethod
    def get_service_list_all(cls):
        ret = k8s_core_api.list_service_for_all_namespaces(watch=False)
        return ret.items

    @classmethod
    def get_service(cls, name, namespace):
        ret = k8s_core_api.read_namespaced_service(name=name, namespace=namespace)
        return ret.items

    @classmethod
    def get_service_status(cls, name, namespace):
        ret = k8s_core_api.read_namespaced_service_status(name=name, namespace=namespace)
        return ret


    # ---------------------------------
    #  Job Methods
    # ---------------------------------

    @classmethod
    def get_job_status(cls, name, namespace):

        result = k8s_batch_api.read_namespaced_job_status(name=name, namespace=namespace)
        return result


    # ---------------------------------
    #  Configmap Methods
    # ---------------------------------

    @classmethod
    def get_config_map_list_all(cls):
        ret = k8s_core_api.list_config_map_for_all_namespaces(watch=False)
        return ret.items


    @classmethod
    def get_config_map_list(cls, namespace):
        ret = k8s_core_api.list_namespaced_config_map(namespace=namespace)
        return ret.items


    # ---------------------------------
    #  Node Methods
    # ---------------------------------

    @classmethod
    def get_node(cls, name):
        ret = k8s_core_api.read_node(name=name)
        return ret.items


    @classmethod
    def get_node_status(cls, name):
        ret = k8s_core_api.read_node_status(name=name)
        return ret


    # ---------------------------------
    # Pod Methods
    # ---------------------------------


    @classmethod
    def get_pod_list_all(cls):
        ret = k8s_core_api.list_pod_for_all_namespaces(watch=False)
        return ret.items

    @classmethod
    def get_pod_list_by_label_selector(cls, namespace, label_selector):
        ret = k8s_core_api.list_namespaced_pod(namespace=namespace, label_selector=label_selector)
        return ret.items

    @classmethod
    def get_pod(cls, name, namespace):
        ret = k8s_core_api.read_namespaced_pod(name=name, namespace=namespace)
        return ret

    @classmethod
    def get_pod_log(cls, name, namespace):
        ret = k8s_core_api.read_namespaced_pod_log(name=name, namespace=namespace)
        return ret

    @classmethod
    def get_pod_status(cls, name, namespace):
        ret = k8s_core_api.read_namespaced_pod_status(name=name, namespace=namespace)
        return ret



    # ---------------------------------
    # PVC Methods
    # ---------------------------------

    @classmethod
    def get_pvc(cls, name, namespace):
        ret = k8s_core_api.read_namespaced_persistent_volume_claim(name=name, namespace=namespace)
        return ret.items

    @classmethod
    def get_pvc_status(cls, name, namespace):
        ret = k8s_core_api.read_namespaced_persistent_volume_claim_status(name=name, namespace=namespace)
        return ret

    # ---------------------------------
    # Ingress Methods
    # ---------------------------------

    @classmethod
    def get_ingress(cls, name, namespace):
        ret = k8s_networking_api.read_namespaced_ingress(name=name, namespace=namespace)
        return ret

    @classmethod
    def get_ingress_status(cls, name, namespace):
        ret = k8s_networking_api.read_namespaced_ingress_status(name=name, namespace=namespace)
        return ret

    @classmethod
    def get_ingress_list_all(cls):
        ret = k8s_networking_api.list_ingress_for_all_namespaces()
        return ret.items

    # --------------------------------
    # Create Methods
    # --------------------------------

    @classmethod
    def create_from_yaml_objects(cls, yaml_objects) -> tuple:

        try:
            result = utils.create_from_yaml(k8s_client=k8s_client,yaml_objects=yaml_objects,verbose=True)
            return result, None

        except ScannerError as se:
            # These errors are yaml format problems
            logger.exception(se)
            raise se

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error


    @classmethod
    def create_from_file(cls, yaml_file):
        try:
            result = utils.create_from_yaml(k8s_client,yaml_file,verbose=True)
            return result, None

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error



    @classmethod
    def create_from_directory(cls, yaml_dir):
        result = utils.create_from_directory(k8s_client, yaml_dir, verbose=True)
        return result


    @classmethod
    def create_node(cls, body):
        result = k8s_core_api.create_node(body=body)
        return result


    @classmethod
    def create_namespace(cls, body):
        result = k8s_core_api.create_namespace(body=body)
        return result

    # --------------------------------
    # Delete Methods
    # --------------------------------

    @classmethod
    def delete_service(cls, name, namespace):
        result = k8s_core_api.delete_namespaced_service(name=name, namespace=namespace)
        return result


    @classmethod
    def delete_job(cls, name, namespace):
        result = k8s_batch_api.delete_namespaced_job(name=name, namespace=namespace)
        return result

    @classmethod
    def delete_pvc(cls, name, namespace):
        result = k8s_core_api.delete_namespaced_persistent_volume_claim(name=name, namespace=namespace)
        return result


    @classmethod
    def delete_pod(cls, name, namespace):
        result = k8s_core_api.delete_namespaced_pod(name=name, namespace=namespace)
        return result

    @classmethod
    def delete_deployment(cls, name, namespace):
        result = k8s_apps_api.delete_namespaced_deployment(name=name, namespace=namespace)
        return result

    @classmethod
    def delete_ingress(cls, name, namespace):
        result = k8s_networking_api.delete_namespaced_ingress(name=name, namespace=namespace)
        return result

