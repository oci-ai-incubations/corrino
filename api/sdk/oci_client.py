# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

import oci
from django.conf import settings
from oci.config import from_file
from oci.container_engine import ContainerEngineClient
from oci.core import ComputeClient, ComputeManagementClient, VirtualNetworkClient
from oci.file_storage import FileStorageClient
from oci.identity import IdentityClient
from oci.limits import LimitsClient, QuotasClient
from oci.object_storage import ObjectStorageClient
from oci.work_requests import WorkRequestClient

logger = logging.getLogger("sdk")

ce_client = None
identity_client = None
compute_client = None
compute_management_client = None
network_client = None
object_storage_client = None
file_storage_client = None
work_request_client = None
limits_client = None
quotas_client = None


def restart_oci_client():
    global ce_client
    global identity_client
    global compute_client
    global compute_management_client
    global network_client
    global object_storage_client
    global file_storage_client
    global work_request_client
    global limits_client
    global quotas_client

    logger.warning("re-initializing OCI SDK clients")

    ce_client = None
    identity_client = None
    compute_client = None
    compute_management_client = None
    network_client = None
    object_storage_client = None
    file_storage_client = None
    work_request_client = None
    limits_client = None
    quotas_client = None


def get_identity_client():
    global identity_client
    service_endpoint = f"https://identity.{settings.REGION_NAME}.oraclecloud.com"

    if identity_client is None:
        if settings.DEVELOPER_MODE:
            identity_client = IdentityClient(
                config=get_config(), service_endpoint=service_endpoint, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY
            )
        else:
            identity_client = IdentityClient(
                config={},
                signer=get_signer(),
                service_endpoint=service_endpoint,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )

    return identity_client


def get_compute_client():
    global compute_client
    service_endpoint = f"https://iaas.{settings.REGION_NAME}.oraclecloud.com"

    if compute_client is None:
        if settings.DEVELOPER_MODE:
            compute_client = ComputeClient(
                config=get_config(), service_endpoint=service_endpoint, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY
            )
        else:
            compute_client = ComputeClient(
                config={},
                signer=get_signer(),
                service_endpoint=service_endpoint,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )

    return compute_client


def get_cm_client():
    global compute_management_client
    service_endpoint = f"https://iaas.{settings.REGION_NAME}.oraclecloud.com"

    if compute_management_client is None:
        if settings.DEVELOPER_MODE:
            compute_management_client = ComputeManagementClient(
                config=get_config(), service_endpoint=service_endpoint, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY
            )
        else:
            compute_management_client = ComputeManagementClient(
                config={},
                signer=get_signer(),
                service_endpoint=service_endpoint,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )
    return compute_management_client


def get_ce_client():
    global ce_client
    service_endpoint = f"https://containerengine.{settings.REGION_NAME}.oraclecloud.com"

    if ce_client is None:
        if settings.DEVELOPER_MODE:
            ce_client = ContainerEngineClient(
                config=get_config(), service_endpoint=service_endpoint, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY
            )
        else:
            ce_client = ContainerEngineClient(
                config={},
                signer=get_signer(),
                service_endpoint=service_endpoint,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )

    return ce_client


def get_network_client():
    global network_client
    service_endpoint = f"https://iaas.{settings.REGION_NAME}.oraclecloud.com"

    if network_client is None:
        if settings.DEVELOPER_MODE:
            network_client = VirtualNetworkClient(
                config=get_config(), service_endpoint=service_endpoint, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY
            )
        else:
            network_client = VirtualNetworkClient(
                config={},
                signer=get_signer(),
                service_endpoint=service_endpoint,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )

    return network_client


def get_object_storage_client():
    global object_storage_client
    service_endpoint = f"https://{settings.TENANCY_NAMESPACE}.objectstorage.{settings.REGION_NAME}.oci.customer-oci.com"

    if object_storage_client is None:
        if settings.DEVELOPER_MODE:
            object_storage_client = ObjectStorageClient(
                config=get_config(), service_endpoint=service_endpoint, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY
            )
        else:
            object_storage_client = ObjectStorageClient(
                config={},
                signer=get_signer(),
                service_endpoint=service_endpoint,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )

    return object_storage_client


def get_file_storage_client():
    global file_storage_client
    service_endpoint = f"https://filestorage.{settings.REGION_NAME}.oraclecloud.com"

    if file_storage_client is None:
        if settings.DEVELOPER_MODE:
            file_storage_client = FileStorageClient(
                config=get_config(), service_endpoint=service_endpoint, retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY
            )
        else:
            file_storage_client = FileStorageClient(
                config={},
                signer=get_signer(),
                service_endpoint=service_endpoint,
                retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY,
            )

    return file_storage_client


def get_work_request_client():
    global work_request_client

    if work_request_client is None:
        if settings.DEVELOPER_MODE:
            work_request_client = WorkRequestClient(config=get_config())
        else:
            work_request_client = WorkRequestClient(config={}, signer=get_signer())

    return work_request_client


def get_limits_client():
    global limits_client

    if limits_client is None:
        if settings.DEVELOPER_MODE:
            limits_client = LimitsClient(config=get_config())
        else:
            limits_client = LimitsClient(config={}, signer=get_signer())

    return limits_client


def get_limits_client_for_region(region_name):
    service_endpoint = f"https://limits.{region_name}.oci.oraclecloud.com"

    if settings.DEVELOPER_MODE:
        client = LimitsClient(config=get_config(), service_endpoint=service_endpoint)
    else:
        client = LimitsClient(config={}, service_endpoint=service_endpoint, signer=get_signer())

    return client


def get_quotas_client():
    global quotas_client

    if quotas_client is None:
        if settings.DEVELOPER_MODE:
            quotas_client = QuotasClient(config=get_config())
        else:
            quotas_client = QuotasClient(config={}, signer=get_signer())

    return quotas_client


def get_config():
    config = from_file(profile_name=settings.OCI_CLI_PROFILE)
    return config


def get_signer():
    signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
    return signer
