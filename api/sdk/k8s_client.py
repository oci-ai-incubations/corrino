# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from django.conf import settings
from kubernetes import client, config

logger = logging.getLogger("sdk")

# developer mode supports calls from your local running Django with cluster accessible via kubectl.
# in-cluster mode requires the Kubernetes ClusterRole otherwise 403 not authorized is thrown.
#
# Loading is wrapped in a try/except so that environments without a kubeconfig
# (CI, unit-test workers, build-time tools that import this module transitively)
# don't crash on import. Any code that *actually* calls into the k8s API will
# fail at call time with a clearer error; tests that mock the API are unaffected.

try:
    if settings.DEVELOPER_MODE:
        config.load_kube_config()
    else:
        config.load_incluster_config()
except config.ConfigException as exc:
    logger.warning(
        "Kubernetes config not loaded at import time; k8s API calls will fail until config is available",
        extra={"error": str(exc), "developer_mode": settings.DEVELOPER_MODE},
    )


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
    logger.warning("re-initializing Kubernetes SDK client")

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
