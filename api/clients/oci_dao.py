from api.clients.oci_clients import get_identity_client, get_compute_client
from django.conf import settings

class OciIdentityDao(object):

    @classmethod
    def get_compartments(cls):
        response = get_identity_client().list_compartments(compartment_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    def get_tenancy_id(cls):
        return settings.TENANCY_ID

    @classmethod
    def get_tenancy(cls):
        response = get_identity_client().get_tenancy(tenancy_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    def get_regions(cls):
        response = get_identity_client().list_regions()
        return response.data

    @classmethod
    def get_region_subscriptions(cls):
        response = get_identity_client().list_region_subscriptions(tenancy_id=cls.get_tenancy_id())
        return response.data


class OciComputeDao(object):

    @classmethod
    def get_compute_shapes(cls):
        response = get_compute_client().list_shapes(compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

