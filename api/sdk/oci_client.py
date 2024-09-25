import logging
import oci
from oci.core import ComputeClient, VirtualNetworkClient
from oci.identity import IdentityClient
from oci.container_engine import ContainerEngineClient
from oci.work_requests import WorkRequestClient
from oci.config import from_file
from django.conf import settings
import logging

logger = logging.getLogger("corrino")

ce_client = None
identity_client = None
compute_client = None
network_client = None
work_request_client = None


def restart_oci_client():

    global ce_client
    global identity_client
    global compute_client
    global network_client
    global work_request_client

    logger.warning(f're-initializing OCI SDK clients')

    ce_client = None
    identity_client = None
    compute_client = None
    network_client = None
    work_request_client = None


def get_identity_client():

    global identity_client
    service_endpoint = f'https://identity.{settings.REGION_NAME}.oraclecloud.com'

    if identity_client is None:
        if settings.DEVELOPER_MODE:
            identity_client = IdentityClient(config=get_config(), service_endpoint=service_endpoint,
                                             retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)
        else:
            identity_client = IdentityClient(config={}, signer=get_signer(), service_endpoint=service_endpoint,
                                             retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)

    return identity_client


def get_compute_client():

    global compute_client
    service_endpoint = f'https://iaas.{settings.REGION_NAME}.oraclecloud.com'

    if compute_client is None:
        if settings.DEVELOPER_MODE:
            compute_client = ComputeClient(config=get_config(), service_endpoint=service_endpoint,
                                           retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)
        else:
            compute_client = ComputeClient(config={}, signer=get_signer(), service_endpoint=service_endpoint,
                                           retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)

    return compute_client


def get_ce_client():

    global ce_client
    service_endpoint = f'https://containerengine.{settings.REGION_NAME}.oraclecloud.com'

    if ce_client is None:
        if settings.DEVELOPER_MODE:
            ce_client = ContainerEngineClient(config=get_config(), service_endpoint=service_endpoint,
                                              retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)
        else:
            ce_client = ContainerEngineClient(config={}, signer=get_signer(), service_endpoint=service_endpoint,
                                              retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)

    return ce_client


def get_network_client():

    global network_client
    service_endpoint = f'https://iaas.{settings.REGION_NAME}.oraclecloud.com'

    if network_client is None:
        if settings.DEVELOPER_MODE:
            network_client = VirtualNetworkClient(config=get_config(), service_endpoint=service_endpoint,
                                                  retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)
        else:
            network_client = VirtualNetworkClient(config={}, signer=get_signer(), service_endpoint=service_endpoint,
                                                  retry_strategy=oci.retry.DEFAULT_RETRY_STRATEGY)

    return network_client


def get_work_request_client():

    global work_request_client

    if work_request_client is None:
        if settings.DEVELOPER_MODE:
            work_request_client = WorkRequestClient(config=get_config())
        else:
            work_request_client = WorkRequestClient(config={}, signer=get_signer())

    return work_request_client



def get_config():

    config = from_file(profile_name=settings.OCI_CLI_PROFILE)
    return config


def get_signer():

    signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
    return signer
