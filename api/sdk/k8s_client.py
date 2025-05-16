from django.conf import settings
from kubernetes import client, config, utils
import logging

logger = logging.getLogger("sdk")

# developer mode supports calls from your local running Django with cluster accessible via kubectl.
# in-cluster mode requires the Kubernetes ClusterRole otherwise 403 not authorized is thrown.

if settings.DEVELOPER_MODE:
    config.load_kube_config()
else:
    config.load_incluster_config()


k8s_client = None
k8s_core_api = None
k8s_apps_api = None
k8s_batch_api = None
k8s_networking_api = None
k8s_version_api = None
k8s_custom_object_api = None
k8s_scheduling_api = None
def restart_k8s_client():

    global k8s_client
    global k8s_core_api
    global k8s_apps_api
    global k8s_batch_api
    global k8s_networking_api
    global k8s_version_api
    global k8s_custom_object_api
    global k8s_scheduling_api
    logger.warning(f're-initializing Kubernetes SDK client')

    k8s_client = None
    k8s_core_api = None
    k8s_apps_api = None
    k8s_batch_api = None
    k8s_networking_api = None
    k8s_version_api = None
    k8s_custom_object_api = None
    k8s_scheduling_api = None
def get_k8s_client():

    global k8s_client

    if k8s_client is None:
        k8s_client = client.ApiClient()

    return k8s_client


def get_k8s_core_api():

    global k8s_core_api

    if k8s_core_api is None:
        k8s_core_api = client.CoreV1Api(api_client=get_k8s_client())

    return k8s_core_api


def get_k8s_apps_api():

    global k8s_apps_api

    if k8s_apps_api is None:
        k8s_apps_api = client.AppsV1Api(api_client=get_k8s_client())

    return k8s_apps_api


def get_k8s_batch_api():

    global k8s_batch_api

    if k8s_batch_api is None:
        k8s_batch_api = client.BatchV1Api(api_client=get_k8s_client())

    return k8s_batch_api


def get_k8s_networking_api():

    global k8s_networking_api

    if k8s_networking_api is None:
        k8s_networking_api = client.NetworkingV1Api(api_client=get_k8s_client())

    return k8s_networking_api


def get_k8s_version_api():

    global k8s_version_api

    if k8s_version_api is None:
        k8s_version_api = client.VersionApi(api_client=get_k8s_client())

    return k8s_version_api

def get_k8s_custom_object_api():

    global k8s_custom_object_api

    if k8s_custom_object_api is None:
        k8s_custom_object_api = client.CustomObjectsApi()

    return k8s_custom_object_api


def get_k8s_scheduling_api():

    global k8s_scheduling_api

    if k8s_scheduling_api is None:
        k8s_scheduling_api = client.SchedulingV1Api(api_client=get_k8s_client())

    return k8s_scheduling_api
