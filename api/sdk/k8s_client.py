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
k8s_core_api = client.CoreV1Api(api_client=k8s_client)
k8s_apps_api = client.AppsV1Api(api_client=k8s_client)

# --------------------------------
# Get Methods
# --------------------------------

def get_pod_list_all():
    ret = k8s_core_api.list_pod_for_all_namespaces(watch=False)
    return ret.items


def get_service_list_all():
    ret = k8s_core_api.list_service_for_all_namespaces(watch=False)
    return ret.items


def get_config_map_list_all():
    ret = k8s_core_api.list_config_map_for_all_namespaces(watch=False)
    return ret.items


def get_config_map_list(namespace):
    ret = k8s_core_api.list_namespaced_config_map(namespace=namespace)
    return ret.items


def get_node(name):
    ret = k8s_core_api.read_node(name=name)
    return ret.items


def get_node_status(name):
    ret = k8s_core_api.read_node_status(name=name)
    return ret.items


def get_service(name, namespace):
    ret = k8s_core_api.read_namespaced_service(name=name, namespace=namespace)
    return ret.items


def get_pod(name, namespace):
    ret = k8s_core_api.read_namespaced_pod(name=name, namespace=namespace)
    return ret.items

# --------------------------------
# Create Methods
# --------------------------------

def create_from_file(yaml_file):
    result = utils.create_from_yaml(k8s_client,yaml_file,verbose=True)
    return result


def create_from_directory(yaml_dir):
    result = utils.create_from_directory(k8s_client, yaml_dir, verbose=True)
    return result


def create_node(body):
    result = k8s_core_api.create_node(body=body)
    return result


def create_namespace(body):
    result = k8s_core_api.create_namespace(body=body)
    return result

# --------------------------------
# Delete Methods
# --------------------------------

def delete_service(name, namespace):
    result = k8s_core_api.delete_namespaced_service(name=name, namespace=namespace)
    return result


def delete_pod(name, namespace):
    result = k8s_core_api.delete_namespaced_pod(name=name, namespace=namespace)
    return result

def delete_deployment(name, namespace):
    result = k8s_apps_api.delete_namespaced_deployment(name=name, namespace=namespace)
    return result




