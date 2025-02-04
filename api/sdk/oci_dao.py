from api.control_plane.sentinel import control_plane_sentinel
from api.sdk.k8s_dao import KubernetesDao
from api.sdk.oci_client import *
import oci
from django.conf import settings
import logging
from typing import List

logger = logging.getLogger("sdk")

class OciIdentityDao(object):

    @classmethod
    def get_compartment_id(cls):
        return settings.COMPARTMENT_ID

    @classmethod
    @control_plane_sentinel(label='get_compartments')
    def get_compartments(cls):
        response = get_identity_client().list_compartments(compartment_id=cls.get_compartment_id())
        return response.data

    @classmethod
    def get_tenancy_id(cls):
        return settings.TENANCY_ID

    @classmethod
    @control_plane_sentinel(label='get_tenancy')
    def get_tenancy(cls):
        response = get_identity_client().get_tenancy(tenancy_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_regions')
    def get_regions(cls):
        response = get_identity_client().list_regions()
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_region_subscriptions')
    def get_region_subscriptions(cls):
        response = get_identity_client().list_region_subscriptions(tenancy_id=cls.get_tenancy_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_availability_domains')
    def get_availability_domains(cls):
        response = get_identity_client().list_availability_domains(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data


class OciComputeDao(object):


    @classmethod
    @control_plane_sentinel(label='get_compute_shapes')
    def get_compute_shapes(cls):

        #         func = get_limits_client().list_limit_values
        #         response = oci.pagination.list_call_get_all_results(list_func_ref=func,
        #                                                             service_name=service_name,
        #                                                             compartment_id=OciIdentityDao.get_tenancy_id())

        func = get_compute_client().list_shapes
        response =  oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                             compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_compute_images')
    def get_compute_images(cls):
        response = get_compute_client().list_images(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_image_shape_compatibility_entries')
    def get_image_shape_compatibility_entries(cls, image_id):
        response = get_compute_client().list_image_shape_compatibility_entries(image_id=image_id)
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_image_shape_compatibility_entry')
    def get_image_shape_compatibility_entry(cls, image_id, shape_name):
        response = get_compute_client().get_image_shape_compatibility_entry(image_id=image_id, shape_name=shape_name)
        return response.data


    @classmethod
    @control_plane_sentinel(label='get_capacity_report')
    def get_capacity_report(cls, shape_name, ocpus, memory_in_gbs, availability_domain):

        shape_config = oci.core.models.CapacityReportInstanceShapeConfig()
        shape_config.memory_in_gbs = memory_in_gbs
        shape_config.ocpus = ocpus

        shape_details = oci.core.models.CreateCapacityReportShapeAvailabilityDetails()
        shape_details.instance_shape = shape_name
        shape_details.instance_shape_config = shape_config

        details = oci.core.models.CreateComputeCapacityReportDetails()
        details.compartment_id = OciIdentityDao.get_compartment_id()
        details.availability_domain = availability_domain
        details.shape_availabilities = [shape_details]

        response = get_compute_client().create_compute_capacity_report(create_compute_capacity_report_details=details)
        return response.data


class OciNetworkDao(object):

    @classmethod
    @control_plane_sentinel(label='get_subnets')
    def get_subnets(cls, vcn_id):
        response = get_network_client().list_subnets(compartment_id=OciIdentityDao.get_compartment_id())

        selection = []
        for subnet in response.data:
            if subnet.vcn_id == vcn_id:
                selection.append(subnet)

        return selection
    
    @classmethod
    @control_plane_sentinel(label="get_private_ip")
    def get_private_ip(cls, private_ip_ocid):
        response = get_network_client().get_private_ip(private_ip_ocid)
        return response.data


class OciContainerEngineDao(object):

    # any node will support at least 31 pods.  Some shapes will support more.  Max per Kubernetes is 110 pods.
    # see https://docs.public.oneportal.content.oci.oraclecloud.com/en-us/iaas/Content/ContEng/Concepts/contengpodnetworking_topic-OCI_CNI_plugin.htm

    DEFAULT_MAX_PODS_PER_NODE = 31

    compatible_image_map = None

    @classmethod
    @control_plane_sentinel(label='get_node_pool')
    def get_node_pool(cls, node_pool_id):
        response = get_ce_client().get_node_pool(node_pool_id=node_pool_id)
        return response.data


    @classmethod
    @control_plane_sentinel(label='create_node_pool')
    def create_node_pool(cls, compartment_id, cluster_id, pool_name, pool_size,
                         node_shape, node_memory_in_gbs, node_ocpu_count,
                         image_id, node_boot_volume_size_in_gbs, subnet_id,
                         availability_domain, cni_type,
                         max_pods_per_node=None, node_metadata=None,
                         node_labels=None):

        """
        """

        # -------------------------------
        # CreateNodePoolDetails
        # -------------------------------

        details = oci.container_engine.models.CreateNodePoolDetails()
        details.name = pool_name
        details.compartment_id = compartment_id
        details.cluster_id = cluster_id
        details.node_shape = node_shape
        details.node_metadata = node_metadata
        details.kubernetes_version = KubernetesDao.get_kubernetes_version()

        if node_labels:
            details.initial_node_labels = []
            for k,v in node_labels.items():
                details.initial_node_labels.append(oci.container_engine.models.KeyValue(key=k,value=v))

        # -------------------------------
        # NodeSourceViaImageDetails
        # -------------------------------

        node_source_details = oci.container_engine.models.NodeSourceViaImageDetails()

        if node_boot_volume_size_in_gbs:
            node_source_details.boot_volume_size_in_gbs = node_boot_volume_size_in_gbs

        node_source_details.image_id = image_id

        # -------------------------------
        # CreateNodeShapeConfigDetails
        # -------------------------------

        node_shape_config_details = oci.container_engine.models.CreateNodeShapeConfigDetails()

        if node_memory_in_gbs:
            node_shape_config_details.memory_in_gbs = float(node_memory_in_gbs)

        if node_ocpu_count:
            node_shape_config_details.ocpus = float(node_ocpu_count)

        # -------------------------------
        # CreateNodePoolNodeConfigDetails
        # -------------------------------

        node_config_details = oci.container_engine.models.CreateNodePoolNodeConfigDetails()

        if not pool_size:
            pool_size = 1

        # If no request of max pods, set to a sufficiently large value

        if max_pods_per_node is None:
            max_pods_per_node = cls.DEFAULT_MAX_PODS_PER_NODE

        node_config_details.size = int(pool_size)
        node_pool_pod_network_option_details = oci.container_engine.models.OciVcnIpNativeNodePoolPodNetworkOptionDetails()
        node_pool_pod_network_option_details.cni_type = cni_type
        node_pool_pod_network_option_details.pod_subnet_ids = [subnet_id]
        node_pool_pod_network_option_details.max_pods_per_node = max_pods_per_node

        placement_config_details = oci.container_engine.models.NodePoolPlacementConfigDetails()
        placement_config_details.availability_domain = availability_domain
        placement_config_details.subnet_id = subnet_id

        details.node_config_details = node_config_details
        details.node_shape_config = node_shape_config_details
        details.node_source_details = node_source_details
        node_config_details.placement_configs = [placement_config_details]
        node_config_details.node_pool_pod_network_option_details = node_pool_pod_network_option_details

        response = get_ce_client().create_node_pool(create_node_pool_details=details)
        oke_work_request_id = response.headers.get('opc-work-request-id')
        return cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)

    #---------------------
    # Autoscaling stuff
    #---------------------
    @classmethod
    @control_plane_sentinel(label='get_cluster_addon')
    def get_addon(cls, cluster_id, addon_name):
        """ Generic addon getter """
        try:
            response = get_ce_client().get_addon(
                cluster_id=cluster_id,
                addon_name=addon_name
            ).data
        except oci.exceptions.ServiceError:
            response = []
        return response


    @classmethod
    @control_plane_sentinel(label='install_named_cluster_addon')
    def install_addon(cls, cluster_id, addon_name, configurations, is_override_existing=False):
        """ Generic addon installer """

        response = get_ce_client().install_addon(
            cluster_id=cluster_id,
            install_addon_details=oci.container_engine.models.InstallAddonDetails(
                addon_name=addon_name,
                configurations=configurations,
                is_override_existing=is_override_existing
            )
        )
        oke_work_request_id = response.headers.get('opc-work-request-id')
        return cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)


    @classmethod
    @control_plane_sentinel(label='delete_named_cluster_addon')
    def disable_addon(cls, cluster_id, addon_name, is_remove_existing_add_on=False):
        """ Generic addon disabler """

        response = get_ce_client().disable_addon(
            cluster_id=cluster_id,
            addon_name=addon_name,
            is_remove_existing_add_on=is_remove_existing_add_on
        )
        oke_work_request_id = response.headers.get('opc-work-request-id')
        return cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)


    @classmethod
    @control_plane_sentinel(label='install_or_disable_autoscaler_addon')
    def install_autoscaler_addon(cls, cluster_id, node_pool_id, min_nodes, max_nodes, remove_policy=False):
        """ Autoscaling specific addon installer """

        logger.debug(f"{remove_policy=}")
        new_policy = f'{min_nodes}:{max_nodes}:{node_pool_id}'
        existing_addon = cls.get_addon(cluster_id=cluster_id, addon_name="ClusterAutoscaler")
        existing_configurations = []
        is_override_existing = False
        # An addon existed for ClusterAutoscaler. Override.
        if existing_addon:
            existing_configurations = existing_addon.configurations
            is_override_existing = True
        logger.debug(f"{existing_addon=}")
        # Addons are at the cluster level. Specifically looking for the ClusterAutoscaler
        # Addon, which can have multiple policies. Filtering down policies in the addon
        # to the "nodes" policy, which looks like:
        # { "key": "nodes", "value": "1:5:ocid1.nodepool...,2:6:ocid1.nodepool..."}
        existing_policies = [
            config.value for config in existing_configurations if config.key == "nodes"
        ]
        combined_policies = ""

        # "nodes" is a single policy that can have multiple, comma separated entries.
        # Update them with new entry if they exist, otherwise create a new one.
        if existing_policies:
            # "1:5:ocid1.nodepool...,2:6:ocid1.nodepool..." bomes:
            # ["1:5:ocid1.nodepool...", "2:6:ocid1.nodepool..."]
            all_policies = existing_policies[0].split(',')
            logger.debug(f'{all_policies=}')
            # Check if node pool already exists in policy
            existing_policy_index = None
            for i, policy in enumerate(all_policies):
                policy_pool_id = policy.split(':')[-1]
                if node_pool_id == policy_pool_id:
                    existing_policy_index = i
                    break
            
            # All policy updates are done via install (even deletes).
            # If a we are removing during decommmission, we delete the item.
            # elif a policy was found, update it.
            # Else, append the new policy if not found.
            logger.debug(f"{existing_policy_index=}")
            if existing_policy_index is not None and remove_policy:
                del all_policies[existing_policy_index]
                logger.debug(f"Deleted existing policy. {all_policies=}")
                # We cannot install a policy with no configurations, so disable it.
                if len(all_policies) == 0:
                    return cls.disable_addon(cluster_id=cluster_id,
                                             addon_name="ClusterAutoscaler",
                                             is_remove_existing_add_on=remove_policy)
            elif existing_policy_index is not None:
                all_policies[existing_policy_index] = new_policy
            else:
                all_policies.append(new_policy)
            # Join the updated policies back into a single string
            combined_policies = ','.join(all_policies)
        else:
            # No existing policies
            combined_policies = new_policy
        logger.debug(f"{combined_policies=}")
        configurations = [
            oci.container_engine.models.AddonConfiguration(
                key="nodes",
                value=combined_policies
            )
        ]
        return cls.install_addon(cluster_id=cluster_id,
                                 addon_name="ClusterAutoscaler",
                                 configurations=configurations,
                                 is_override_existing=is_override_existing)
    
    #---------------------
    # End Autoscaling Stuff
    #---------------------

    @classmethod
    @control_plane_sentinel(label='get_oke_work_request')
    def get_oke_work_request(cls, oke_work_request_id):

        response = get_ce_client().get_work_request(work_request_id=oke_work_request_id)
        return response.data

    # @classmethod
    # def get_oke_work_request(cls, oke_work_request_id):
    #
    #     try:
    #         response = get_ce_client().get_work_request(work_request_id=oke_work_request_id)
    #         return response.data
    #
    #     except Exception as e:
    #         logger.exception(e)
    #         raise ControlPlaneError(f'error / get_oke_work_request / {e}')

    @classmethod
    @control_plane_sentinel(label='get_oke_work_request_errors')
    def get_oke_work_request_errors(cls, compartment_id, oke_work_request_id):
        response = get_ce_client().list_work_request_errors(compartment_id=compartment_id,
                                                            work_request_id=oke_work_request_id)
        return response.data

    # @classmethod
    # def get_oke_work_request_errors(cls, compartment_id, oke_work_request_id):
    #     try:
    #         response = get_ce_client().list_work_request_errors(compartment_id=compartment_id,
    #                                                             work_request_id=oke_work_request_id)
    #         return response.data
    #
    #     except Exception as e:
    #         logger.exception(e)
    #         raise ControlPlaneError(f'error / get_oke_work_request_errors / {e}')

    @classmethod
    @control_plane_sentinel(label='list_oke_work_requests')
    def list_oke_work_requests(cls):
        response = get_ce_client().list_work_requests(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='list_oke_work_requests')
    def delete_node_pool(cls, node_pool_id):

        response = get_ce_client().delete_node_pool(node_pool_id=node_pool_id)
        oke_work_request_id = response.headers.get('opc-work-request-id')
        work_request = cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)
        return work_request

    # @classmethod
    # def delete_node_pool(cls, node_pool_id):
    #
    #     try:
    #         response = get_ce_client().delete_node_pool(node_pool_id=node_pool_id)
    #         oke_work_request_id = response.headers.get('opc-work-request-id')
    #         work_request = cls.get_oke_work_request(oke_work_request_id=oke_work_request_id)
    #         return work_request
    #
    #     except Exception as e:
    #         logger.exception(e)
    #         raise ControlPlaneError(f'error / delete_node_pool / {e}')

    @classmethod
    @control_plane_sentinel(label='get_oke_cluster')
    def get_oke_cluster(cls, cluster_id):

        response = get_ce_client().get_cluster(cluster_id=cluster_id)
        return response.data


    @classmethod
    @control_plane_sentinel(label='get_oke_node_pool_options')
    def get_oke_node_pool_options(cls, oke_cluster_id):

        response = get_ce_client().get_node_pool_options(oke_cluster_id)
        return response.data



class OciWorkRequestDao(object):

    @classmethod
    @control_plane_sentinel(label='get_work_request')
    def get_request(cls, work_request_id):
        response = get_work_request_client().get_work_request(work_request_id=work_request_id)
        return response.data

    @classmethod
    @control_plane_sentinel(label='list_work_requests')
    def list_work_requests(cls):
        response = get_work_request_client().list_work_requests(compartment_id=OciIdentityDao.get_compartment_id())
        return response.data


class OciLimitsDao(object):

    @classmethod
    @control_plane_sentinel(label='get_resource_availability')
    def get_resource_availability(cls, service_name, limit_name):
        response = get_limits_client().get_resource_availability(service_name=service_name,
                                                                 limit_name=limit_name,
                                                                 compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='get_compute_resource_availability')
    def get_compute_resource_availability(cls, limit_name, availability_domain):
        response = get_limits_client().get_resource_availability(service_name='compute',
                                                                 limit_name=limit_name,
                                                                 availability_domain=availability_domain,
                                                                 compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_limit_values')
    def list_limit_values(cls, service_name):

        func = get_limits_client().list_limit_values
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            service_name=service_name,
                                                            compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_compute_limit_values')
    def list_compute_limit_values(cls):

        func = get_limits_client().list_limit_values
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            service_name="compute",
                                                            compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_compute_limit_values_for_region')
    def list_compute_limit_values_for_region(cls, region_name):
        response = get_limits_client_for_region(region_name=region_name).list_limit_values(service_name="compute",
                                                                                           compartment_id=OciIdentityDao.get_tenancy_id(),
                                                                                           limit=None)
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_limit_definitions')
    def list_limit_definitions(cls):
        response = get_limits_client().list_limit_definitions(compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_compute_limit_definitions')
    def list_compute_limit_definitions(cls):

        response = oci.pagination.list_call_get_all_results(get_limits_client().list_limit_definitions,
                                                            compartment_id=OciIdentityDao.get_tenancy_id(),
                                                            service_name='compute')
        size1 = len(response.data)

        response = get_limits_client().list_limit_definitions(compartment_id=OciIdentityDao.get_tenancy_id(),
                                                              service_name='compute')
        size2 = len(response.data)

        return response.data

    @classmethod
    # @control_plane_sentinel(label='list_services')
    def list_services(cls):
        response = get_limits_client().list_services(compartment_id=OciIdentityDao.get_tenancy_id())
        return response.data
    
    @classmethod
    def list_compute_limit_values_for_home_region(cls, tenancy_ocid: str):
        """
        Retrieves all limit values for service_name='compute' in the tenancy's home region.
        Returns a list of oci.limits.models.LimitValueSummary objects.
        """
        # 1. Get the tenancy object so we can find its home region key
        tenancy = OciIdentityDao.get_tenancy()  # must return a Tenancy object
        home_region_key = tenancy.home_region_key

        # 2. Get the actual region name from the region key
        region_list = OciIdentityDao.get_regions()  # must return [oci.identity.models.Region]
        home_region_name = None
        for reg in region_list:
            if reg.key == home_region_key:
                home_region_name = reg.name
                break
        if not home_region_name:
            raise RuntimeError(f"Could not find home region name for key {home_region_key}")

        # 3. Build a LimitsClient for the home region
        limits_client = get_limits_client_for_region(home_region_name)

        # 4. Paginate over list_limit_values for the entire tenancy
        #    and service_name = "compute"
        all_limit_values = []
        paginator = oci.pagination.list_call_get_all_results(
            limits_client.list_limit_values,
            compartment_id=tenancy_ocid,    # Root compartment = your Tenancy OCID
            service_name='compute'
        )
        all_limit_values.extend(paginator.data)

        return all_limit_values
    
    @classmethod
    def list_compute_limits_values_for_region(cls, tenancy_ocid: str, region_name: str):
        """
        Retrieves 'compute' limit values for a specific region in the tenancy,
        checking both 'REGION' scope and each 'AD' scope in that region.

        1. Use the home-region identity client if needed (for governance),
           but the actual limit calls are made with the region_name you pass in.
        2. Return a list of oci.limits.models.LimitValueSummary objects.
        """

        # 1) Load Tenancy to find home_region_key (if needed for identity calls)
        tenancy = OciIdentityDao.get_tenancy()
        home_region_key = tenancy.home_region_key

        # 2) (Optional) Build an IdentityClient for home region, if you need it to list regions, etc.
        #    For example, if your OciIdentityDao already handles using the home region,
        #    you may skip building a separate client here.
        #    We'll assume OciIdentityDao uses home region under the hood.

        # 3) Build a LimitsClient specifically for the requested region_name
        #    Because the "list_limit_values" call *must* be made in the region
        #    whose limits you want to retrieve.
        logger.debug(f"Creating LimitsClient for region: {region_name}")
        limits_client = get_limits_client_for_region(region_name)

        # 4) Gather all limit values
        #    (a) Region-level limits (scope_type=REGION)
        all_limit_values = []

        logger.debug(f"Listing compute limit values for region scope in {region_name}...")
        region_limits = oci.pagination.list_call_get_all_results(
            limits_client.list_limit_values,
            compartment_id=tenancy_ocid,
            service_name="compute",
            scope_type="REGION"
        ).data

        all_limit_values.extend(region_limits)

        # 5) For each Availability Domain in this region, fetch AD-scoped limits (scope_type=AD).
        #    First, get *all* ADs from OciIdentityDao (or your ComputeInterface),
        #    then filter them by region_name. The "ad.name" typically includes the region.
        ads_for_region = OciIdentityDao.get_availability_domains()  # returns a list of AD objects

        logger.debug("ads_for_region => region=%s, matched=%d AD(s)", region_name, len(ads_for_region))

        logger.debug(f"Found {len(ads_for_region)} ADs for region {region_name}. Fetching AD-based limits...")

        for ad in ads_for_region:
            ad_name = ad.name
            logger.debug(f"Fetching AD-limits for availability domain: {ad_name}")
            ad_limits = oci.pagination.list_call_get_all_results(
                limits_client.list_limit_values,
                compartment_id=tenancy_ocid,
                service_name="compute",
                scope_type="AD",
                availability_domain=ad_name
            ).data
            all_limit_values.extend(ad_limits)

        logger.debug(f"Total {len(all_limit_values)} compute LimitValueSummary objects retrieved for region {region_name}")
        return all_limit_values
    

    @classmethod
    def get_compute_resource_availabilities_for_limit(cls, region_name: str, limit_name: str, limit_scope: str, ad_names: list):
        """
        Retrieves ResourceAvailability for a single compute limit name in the specified region,
        returning either region-level or AD-level calls depending on the limit's scopeType.

        If scopeType=REGION (or GLOBAL), we do a single region-level call.
        If scopeType=AD, we do a separate call for each AD.

        Returns a dictionary of the form:
        {
        "limit_name": "standard-e5-core-count",
        "region_name": "eu-frankfurt-1",
        "region_availability": {
            "available": ...,
            "effective_quota_value": ...,
            "fractional_availability": ...,
            "fractional_usage": ...,
            "used": ...
        },
        "ad_availabilities": [
            {
            "availability_domain": "EU-FRANKFURT-1-AD-1",
            "available": ...,
            "effective_quota_value": ...,
            "fractional_availability": ...,
            "fractional_usage": ...,
            "used": ...
            },
            ...
        ]
        }
        """
        # 1) Create a LimitsClient for the desired region
        limits_client = get_limits_client_for_region(region_name)

        # 2) Retrieve the root compartment (tenancy) and find the scopeType for this limit_name
        tenancy_id = OciIdentityDao.get_tenancy_id()
        # all_limit_vals = cls.list_compute_limits_values_for_region(tenancy_id, region_name)
        # limit_scope_type = None
        # limit_availability_domain = None
        # for lv in all_limit_vals:
        #     if lv.name == limit_name:
        #         logger.debug(f"limit: {lv}")
        #         limit_scope_type = lv.scope_type
        #         limit_availability_domain = lv.availability_domain
        #         break

        # if not limit_scope_type:
        #     raise ValueError(f"Cannot find limit_name={limit_name} in region={region_name} when listing compute limit values.")

        # logger.debug(f"limit_name={limit_name}, scopeType={limit_scope_type}")

        # Prepare the final structure
        ad_avail_list = []
        region_availability = {}

        # 3) If scopeType=REGION or GLOBAL => do only region-level
        if limit_scope in ["REGION", "GLOBAL", None]:
            logger.debug(f"Performing region-level get_resource_availability for limit={limit_name}")
            region_ra_data = limits_client.get_resource_availability(
                service_name="compute",
                limit_name=limit_name,
                compartment_id=tenancy_id
            ).data
            region_availability = {
                "quota_policy_in_effect": "false" if region_ra_data.effective_quota_value is None else "true",
                "remaining_quota": region_ra_data.fractional_availability,
                "quota_used": region_ra_data.fractional_usage,           
            }

        # 4) If scopeType=AD => do only AD-level calls
        elif limit_scope == "AD":
            logger.debug(f"Performing AD-level get_resource_availability for limit={limit_name}")
            for ad in ad_names:
                try:
                    ad_ra_data = limits_client.get_resource_availability(
                        service_name="compute",
                        limit_name=limit_name,
                        compartment_id=tenancy_id,
                        availability_domain=ad
                    ).data

                    ad_avail_list.append({
                        "availability_domain": ad,
                        "quota_policy_in_effect": "false" if ad_ra_data.effective_quota_value is None else "true",
                        "remaining_quota": ad_ra_data.fractional_availability,
                        "quota_used": ad_ra_data.fractional_usage,
                    })

                except oci.exceptions.ServiceError as e:
                    # If we get a 400 InvalidParameter error, log a warning & skip
                    if e.status == 400 and "InvalidParameter" in e.code:
                        logger.warning(
                            f"Skipping AD={ad} for limit_name={limit_name}; "
                            f"service returned {e.status} {e.code}: {e.message}"
                        )
                        continue
                    # Otherwise, re-raise the exception
                    raise

        else:
            # You can handle other scope types if needed
            raise ValueError(f"Unsupported scopeType={limit_scope} for limit_name={limit_name}")

        # 5) Build & return final result
        return {
            "limit_name": limit_name,
            "limit_scope": limit_scope,
            "region_name": region_name,
            "region_availability": region_availability,
            "ad_availabilities": ad_avail_list
        }





class OciObjectStorageDao(object):

    @classmethod
    @control_plane_sentinel(label='get_bucket_list')
    def get_bucket_list(cls):

        func = get_object_storage_client().list_buckets
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            namespace_name=settings.TENANCY_NAMESPACE,
                                                            compartment_id=OciIdentityDao.get_compartment_id())
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_object_list')
    def get_object_list(cls, bucket_name):

        func = get_object_storage_client().list_objects
        response = oci.pagination.list_call_get_all_results(list_func_ref=func,
                                                            bucket_name=bucket_name)
        return response.data

    @classmethod
    @control_plane_sentinel(label='get_bucket_info')
    def get_bucket_info(cls, bucket_name):
        """
        Returns the bucket object if accessible, otherwise None
        """

        try:
            response = get_object_storage_client().get_bucket(namespace_name=settings.TENANCY_NAMESPACE,
                                                              bucket_name=bucket_name)
            return response.data
        except oci.exceptions.ServiceError as error:
            logger.warning(f'unable to fetch bucket information / {bucket_name} / {error.code}')

        return None


    @classmethod
    @control_plane_sentinel(label='create_bucket')
    def create_bucket(cls, bucket_name):

        details = oci.object_storage.models.CreateBucketDetails()
        response = get_object_storage_client().create_bucket(namespace_name=settings.TENANCY_NAMESPACE,
                                                             create_bucket_details=details)
        return response.data


    @classmethod
    @control_plane_sentinel(label='is_bucket_accessible')
    def is_bucket_accessible(cls, bucket_name):

        try:
            response = cls.get_bucket_info(bucket_name=bucket_name)
            return response.data

        except Exception as e:
            return False


class OciFileStorageDao(object):

    @classmethod
    @control_plane_sentinel(label="get_file_system")
    def get_file_system(cls, file_system_ocid):
        try:
            response = get_file_storage_client().get_file_system(file_system_id=file_system_ocid)
            return response.data
        except oci.exceptions.ServiceError as error:
            logger.warning(f'unable to fetch file system information for ocid / {file_system_ocid} / {error.code}')
        return None
    
    @classmethod
    @control_plane_sentinel(label="get_mount_target")
    def get_mount_target(cls, mount_target_ocid):
        try:
            response = get_file_storage_client().get_mount_target(mount_target_id=mount_target_ocid)
            return response.data
        except oci.exceptions.ServiceError as error:
            logger.warning(f'unable to fetch mount target information for ocid / {mount_target_ocid} / {error.code}')
        return None
    
    @classmethod
    @control_plane_sentinel(label="list_exports")
    def list_exports(cls):
        list_func = get_file_storage_client().list_exports
        response = oci.pagination.list_call_get_all_results(list_func_ref=list_func,
                                                            compartment_id=OciIdentityDao.get_compartment_id())
        return response.data
