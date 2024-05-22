import logging
import oci
from oci.config import from_file
from django.conf import settings



identity_client = None

def get_identity_client():

    global identity_client
    service_endpoint = f'https://identity.{settings.REGION_NAME}.oraclecloud.com'

    if identity_client is None:
        if settings.DEVELOPER_MODE:
            identity_client = oci.identity.IdentityClient(config=get_config(), service_endpoint=service_endpoint)
        else:
            identity_client = oci.identity.IdentityClient(config={}, signer=get_signer(), service_endpoint=service_endpoint)

    return identity_client


def get_config():
    config = from_file(profile_name=settings.OCI_CLI_PROFILE)
    return config

def get_signer():
    signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
    return signer


