from django.conf import settings
from kubernetes import client, config, utils
import logging

logger = logging.getLogger("app")

# developer mode supports calls from your local running Django with cluster accessible via kubectl.
# in-cluster mode requires the Kubernetes ClusterRole otherwise 403 not authorized is thrown.

if settings.DEVELOPER_MODE:
    config.load_kube_config()
else:
    config.load_incluster_config()

k8s_client = client.ApiClient()
k8s_api = client.CoreV1Api(api_client=k8s_client)


def get_pod_list_all():
    ret = k8s_api.list_pod_for_all_namespaces(watch=False)
    return ret.items


def get_service_list_all():
    ret = k8s_api.list_service_for_all_namespaces(watch=False)
    return ret.items


def get_config_map_list_all():
    ret = k8s_api.list_config_map_for_all_namespaces(watch=False)
    return ret.items


def get_config_map_list(namespace):
    ret = k8s_api.list_namespaced_config_map(namespace=namespace)
    return ret.items


def get_node(name):
    ret = k8s_api.read_node(name=name)
    return ret.items


def get_node_status(name):
    ret = k8s_api.read_node_status(name=name)
    return ret.items


def get_service(name, namespace):
    ret = k8s_api.read_namespaced_service(name=name, namespace=namespace)
    return ret.items


def get_pod(name, namespace):
    ret = k8s_api.read_namespaced_pod(name=name, namespace=namespace)
    return ret.items


def apply_from_file(yaml_file):
    result = utils.create_from_yaml(k8s_client,yaml_file,verbose=True)
    return result



