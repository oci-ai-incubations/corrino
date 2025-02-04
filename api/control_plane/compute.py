
from cachetools import TTLCache

from api.exceptions import RecipeError
from api.sdk.oci_dao import OciIdentityDao, OciComputeDao, OciLimitsDao
from project import settings

import logging

logger = logging.getLogger('control')

class ComputeInterface(object):

    cache = TTLCache(maxsize=10, ttl=60)

    @classmethod
    def get_availability_domains(cls):

        ad_list = cls.cache.get('ad_list')
        if ad_list:
            return ad_list

        ad_list = OciIdentityDao.get_availability_domains()
        cls.cache['ad_list'] = ad_list
        return ad_list


    @classmethod
    def is_shape_reporting_gpus(cls, shape_name):

        gpus = cls.get_shape_gpu_count(shape_name=shape_name)
        return True if gpus > 0 else False


    @classmethod
    def get_shape_gpu_count(cls, shape_name):

        shape = cls.get_shape_for_name(shape_name=shape_name)
        if shape:
            if shape.gpus:
                return shape.gpus

        return 0

    @classmethod
    def get_shape_for_name(cls, shape_name):

        shape_map = cls.get_compute_shapes_map()
        shape = shape_map.get(shape_name)
        return shape


    @classmethod
    def get_compute_shapes(cls):

        shape_list = cls.cache.get('shape_list')
        if shape_list:
            return shape_list

        shape_list = OciComputeDao.get_compute_shapes()
        cls.cache['shape_list'] = shape_list
        return shape_list


    @classmethod
    def get_compute_shapes_map(cls):

        shape_map = cls.cache.get('shape_map')
        if shape_map:
            return shape_map

        shape_map = {}
        for shape_record in cls.get_compute_shapes():
            shape_name = shape_record.shape
            shape_map[shape_name] = shape_record

        cls.cache['shape_map'] = shape_map
        return shape_map


    @classmethod
    def get_shape_availability_report(cls, shape_name):
        """
        Retrieves spot availability for a given shape name.
        """
        logger.debug(f"shape_name: {shape_name}")
        shapes_map = cls.get_compute_shapes_map()
        shape = shapes_map.get(shape_name)

        availability = []
        report = {'shape': shape_name, 'total': 0, 'where': availability}

        if shape is None:
            return report

        ocpus = shape.ocpus
        memory_in_gbs = shape.memory_in_gbs
        availability_domains = cls.get_availability_domains()
        total = 0

        for ad in availability_domains:
            results = OciComputeDao.get_capacity_report(shape_name=shape_name,
                                                        ocpus=ocpus,
                                                        memory_in_gbs=memory_in_gbs,
                                                        availability_domain=ad.name)

            available_list = results.shape_availabilities
            for available in available_list:
                record = {
                    'availability_domain': ad.name,
                    'count' : available.available_count
                }

                # Test for None value.
                if available.available_count is not None:
                    total += available.available_count

                availability.append(record)

        report['total'] = total
        return report


    @classmethod
    def get_gpu_shape_availability_report(cls):
        """
        Retrieves spot availability for all shapes that have GPUs
        """

        gpu_report = []
        shapes_map = cls.get_compute_shapes_map()
        for key, shape in shapes_map.items():
            if shape.gpus is not None and shape.gpus > 0:
                logger.debug(f'get_gpu_shape_availability_report / {key}')
                entry = cls.get_shape_availability_report(key)
                gpu_report.append(entry)

        return gpu_report
    
    @classmethod
    def get_gpu_shapes(cls):

        shape_list = cls.cache.get('shape_list')
        if shape_list:
            return shape_list

        shape_list = OciComputeDao.get_compute_shapes()
        cls.cache['shape_list'] = shape_list
        
        # Filter the shape_list to only include shapes with gpus not None and > 0.
        gpu_shapes = [
            shape for shape in shape_list
            if shape.gpus is not None and shape.gpus > 0
        ]

        
        return gpu_shapes

    @classmethod
    def get_limit_names_for_shape(cls):
        """
        Returns a list of dictionaries, each containing the 'shape' and its associated 'quota_names'
        """
        shapes = cls.get_compute_shapes()
        shapes_with_quota = []
        for shape_item in shapes:
            shape_name = shape_item.shape          # use attribute access instead of subscript
            quota_names = shape_item.quota_names     # same here
            shapes_with_quota.append({
                "shape": shape_name,
                "quota_names": quota_names
            })
        return shapes_with_quota
    
    @classmethod
    def get_limit_names_for_gpu_shapes(cls):
        """
        Returns a list of dictionaries, each containing the 'shape' and its associated 'quota_names'
        """
        shapes = cls.get_gpu_shapes()
        shapes_with_quota = []
        for shape_item in shapes:
            shape_name = shape_item.shape          # use attribute access instead of subscript
            quota_names = shape_item.quota_names     # same here
            shapes_with_quota.append({
                "shape": shape_name,
                "quota_names": quota_names
            })
        return shapes_with_quota
    

    @classmethod
    def get_limit_values_for_all_shapes(cls):
        """
        For each compute shape, retrieve the OCI limit values (quotas) for the quota names declared
        on that shape, grouped by availability domain. Output format (example):

            [
              {
                "shape": "BM.Standard.E5.192",
                "quotas": [
                  {
                    "quota_name": "standard-e5-core-count",
                    "region_value": 100,
                    "ad_values": [
                      {"ad_name": "Uocm:US-ASHBURN-AD-1", "limit_value": 50},
                      {"ad_name": "Uocm:US-ASHBURN-AD-2", "limit_value": 40}
                    ]
                  },
                  {
                    "quota_name": "standard-e5-memory-count",
                    "region_value": 512,
                    "ad_values": [
                      {"ad_name": "Uocm:US-ASHBURN-AD-1", "limit_value": 256},
                      {"ad_name": "Uocm:US-ASHBURN-AD-2", "limit_value": 128}
                    ]
                  }
                ]
              },
              ...
            ]
        """

        # 1. Get the shapes + the specific quota names each shape references
        shapes_with_quota = cls.get_limit_names_for_all_shapes()
        if not shapes_with_quota:
            return []

        # 2. Retrieve region name from Django settings
        region_name = settings.REGION_NAME
        logger.info(f"Fetching compute limits from region: {region_name}")

        # 3. Retrieve the tenancy (root compartment), needed for the compartment_id parameter
        tenancy = OciIdentityDao.get_tenancy()  # must return Tenancy model
        tenancy_ocid = tenancy.id

        # 4. Call your OciLimitsDao method that returns region-level + AD-level limit values
        #    for the 'compute' service in the specified region.
        all_limit_values = OciLimitsDao.list_compute_limits_values_for_region(tenancy_ocid, region_name)

        # 5. Build a lookup dictionary keyed by limit_name. Each entry has:
        #    {
        #       "region_value": <some number>,
        #       "ads": {
        #            "<ad_name>": <some number>,
        #            ...
        #       }
        #    }
        limit_lookup = {}
        for lv in all_limit_values:
            limit_name = getattr(lv, 'name', None)
            scope_type = getattr(lv, 'scope_type', None)  # e.g. 'REGION' or 'AD'
            ad_name = getattr(lv, 'availability_domain', None)
            limit_val = getattr(lv, 'value', None)

            if not limit_name:
                continue

            # Ensure the dictionary entry for this limit_name exists
            if limit_name not in limit_lookup:
                limit_lookup[limit_name] = {
                    "region_value": None,
                    "ads": {}
                }

            # Fill in region-level or AD-level
            if scope_type == "REGION":
                limit_lookup[limit_name]["region_value"] = limit_val
            elif scope_type == "AD" and ad_name:
                limit_lookup[limit_name]["ads"][ad_name] = limit_val
            
            limit_lookup[limit_name]["scope_type"] = scope_type

        # 6. Construct the final data structure grouped by shape and then by quota
        final_data = []
        for shape_info in shapes_with_quota:
            shape_name = shape_info["shape"]
            shape_quota_names = shape_info["quota_names"]

            quotas_for_shape = []
            for q_name in shape_quota_names:
                # Retrieve region_value + AD dictionary from limit_lookup, or None if missing
                lookup_entry = limit_lookup.get(q_name, {})
                individual_scope_type = lookup_entry.get("scope_type",)
                region_val = lookup_entry.get("region_value")
                ad_values_dict = lookup_entry.get("ads", {})

                # Convert AD dict -> list of {"ad_name": ..., "limit_value": ...}
                ad_values_list = []
                for ad_key, ad_lval in ad_values_dict.items():
                    ad_values_list.append({
                        "ad_name": ad_key,
                        "limit_value": ad_lval
                    })

                quotas_for_shape.append({
                    "quota_name": q_name,
                    "scope_type": individual_scope_type,
                    "region_value": region_val,
                    "ad_values": ad_values_list
                })

            final_data.append({
                "shape": shape_name,
                "quotas": quotas_for_shape
            })

        return final_data
    
    @classmethod
    def get_limit_values_for_gpu_shapes(cls):
        """
        For each gpu compute shape, retrieve the OCI limit values (quotas) for the quota names declared
        on that shape, grouped by availability domain. Output format (example):

            [
              {
                "shape": "BM.Standard.E5.192",
                "quotas": [
                  {
                    "quota_name": "standard-e5-core-count",
                    "region_value": 100,
                    "ad_values": [
                      {"ad_name": "Uocm:US-ASHBURN-AD-1", "limit_value": 50},
                      {"ad_name": "Uocm:US-ASHBURN-AD-2", "limit_value": 40}
                    ]
                  },
                  {
                    "quota_name": "standard-e5-memory-count",
                    "region_value": 512,
                    "ad_values": [
                      {"ad_name": "Uocm:US-ASHBURN-AD-1", "limit_value": 256},
                      {"ad_name": "Uocm:US-ASHBURN-AD-2", "limit_value": 128}
                    ]
                  }
                ]
              },
              ...
            ]
        """

        # 1. Get the shapes + the specific quota names each shape references
        shapes_with_quota = cls.get_limit_names_for_gpu_shapes()
        if not shapes_with_quota:
            return []

        # 2. Retrieve region name from Django settings
        region_name = settings.REGION_NAME
        logger.info(f"Fetching compute limits from region: {region_name}")

        # 3. Retrieve the tenancy (root compartment), needed for the compartment_id parameter
        tenancy = OciIdentityDao.get_tenancy()  # must return Tenancy model
        tenancy_ocid = tenancy.id

        # 4. Call your OciLimitsDao method that returns region-level + AD-level limit values
        #    for the 'compute' service in the specified region.
        all_limit_values = OciLimitsDao.list_compute_limits_values_for_region(tenancy_ocid, region_name)

        # 5. Build a lookup dictionary keyed by limit_name. Each entry has:
        #    {
        #       "region_value": <some number>,
        #       "ads": {
        #            "<ad_name>": <some number>,
        #            ...
        #       }
        #    }
        limit_lookup = {}
        for lv in all_limit_values:
            limit_name = getattr(lv, 'name', None)
            scope_type = getattr(lv, 'scope_type', None)  # e.g. 'REGION' or 'AD'
            ad_name = getattr(lv, 'availability_domain', None)
            limit_val = getattr(lv, 'value', None)

            if not limit_name:
                continue

            # Ensure the dictionary entry for this limit_name exists
            if limit_name not in limit_lookup:
                limit_lookup[limit_name] = {
                    "region_value": None,
                    "ads": {}
                }

            # Fill in region-level or AD-level
            if scope_type == "REGION":
                limit_lookup[limit_name]["region_value"] = limit_val
            elif scope_type == "AD" and ad_name:
                limit_lookup[limit_name]["ads"][ad_name] = limit_val
            
            limit_lookup[limit_name]["scope_type"] = scope_type

        # 6. Construct the final data structure grouped by shape and then by quota
        final_data = []
        for shape_info in shapes_with_quota:
            shape_name = shape_info["shape"]
            shape_quota_names = shape_info["quota_names"]

            quotas_for_shape = []
            for q_name in shape_quota_names:
                # Retrieve region_value + AD dictionary from limit_lookup, or None if missing
                lookup_entry = limit_lookup.get(q_name, {})
                individual_scope_type = lookup_entry.get("scope_type",)
                region_val = lookup_entry.get("region_value")
                ad_values_dict = lookup_entry.get("ads", {})

                # Convert AD dict -> list of {"ad_name": ..., "limit_value": ...}
                ad_values_list = []
                for ad_key, ad_lval in ad_values_dict.items():
                    ad_values_list.append({
                        "ad_name": ad_key,
                        "limit_value": ad_lval
                    })

                quotas_for_shape.append({
                    "quota_name": q_name,
                    "scope_type": individual_scope_type,
                    "region_value": region_val,
                    "ad_values": ad_values_list
                })

            final_data.append({
                "shape": shape_name,
                "quotas": quotas_for_shape
            })

        return final_data
    
    @classmethod
    def get_quota_and_capacity_for_all_shapes(cls):
        # 1) Get shapes + quotas from existing method
        shapes_quota_values = cls.get_limit_values_for_all_shapes()  # already includes shape + "quotas" array
        gpu_shapes = cls.get_gpu_shapes()
        
        region_name = settings.REGION_NAME
        final_data = []

        # 2) For each shape
        for shape_entry in shapes_quota_values[:5]:
            shape_name = shape_entry["shape"]
            capacity = cls.get_shape_availability_report(shape_name)
            # Remove the "shape" key from the capacity dictionary if it exists.
            capacity.pop("shape", None)
            shape_quota_list = shape_entry["quotas"]  # array of {quota_name, region_value, ad_values, ...}

            # We'll build a new "quotas" array that includes raw availability info
            quotas_with_ra = []

            for quota_item in shape_quota_list:
                quota_name = quota_item["quota_name"]
                ad_names = [ad["ad_name"] for ad in quota_item["ad_values"]]
                # 3) Get the raw resource availability for this limit from OciLimitsDao
                #    (You may have named the method differently)
                # cls, region_name: str, limit_name: str, limit_scope: str, ad_names: list
                ra_list = OciLimitsDao.get_compute_resource_availabilities_for_limit(
                    region_name=region_name, 
                    limit_name=quota_name,
                    limit_scope=quota_item["scope_type"],
                    ad_names=ad_names
                )
                # ra_list is an array of dicts, each for region-scope or AD-scope

                # Remove the "region_name" key from the quota object if it exists
                ra_list.pop("region_name", None)
                    
                # If "region_availability" is an empty dictionary, remove it.
                if "region_availability" in ra_list and ra_list["region_availability"] == {}:
                    ra_list.pop("region_availability")

                # If "ad_availabilities" is an empty dictionary, remove it.
                if "ad_availabilities" in ra_list and len(ra_list["ad_availabilities"]) == 0:
                    ra_list.pop("ad_availabilities")
                
                # 4) Build the new structure
                quotas_with_ra.append(ra_list)

            final_data.append({
                "shape": shape_name,
                "region": region_name,
                "capacity": capacity,
                "quotas": quotas_with_ra
            })

        return final_data
    

    @classmethod
    def get_quota_and_capacity_for_gpu_shapes(cls):
        # 1) Get shapes + quotas from existing method
        shapes_quota_values = cls.get_limit_values_for_gpu_shapes()  # already includes shape + "quotas" array
        gpu_shapes = cls.get_gpu_shapes()
        
        region_name = settings.REGION_NAME
        final_data = []

        # 2) For each shape
        for shape_entry in shapes_quota_values[:5]:
            shape_name = shape_entry["shape"]
            capacity = cls.get_shape_availability_report(shape_name)
            # Remove the "shape" key from the capacity dictionary if it exists.
            capacity.pop("shape", None)
            shape_quota_list = shape_entry["quotas"]  # array of {quota_name, region_value, ad_values, ...}

            # We'll build a new "quotas" array that includes raw availability info
            quotas_with_ra = []

            for quota_item in shape_quota_list:
                quota_name = quota_item["quota_name"]
                ad_names = [ad["ad_name"] for ad in quota_item["ad_values"]]
                # 3) Get the raw resource availability for this limit from OciLimitsDao
                #    (You may have named the method differently)
                # cls, region_name: str, limit_name: str, limit_scope: str, ad_names: list
                ra_list = OciLimitsDao.get_compute_resource_availabilities_for_limit(
                    region_name=region_name, 
                    limit_name=quota_name,
                    limit_scope=quota_item["scope_type"],
                    ad_names=ad_names
                )
                # ra_list is an array of dicts, each for region-scope or AD-scope

                # Remove the "region_name" key from the quota object if it exists
                ra_list.pop("region_name", None)
                    
                # If "region_availability" is an empty dictionary, remove it.
                if "region_availability" in ra_list and ra_list["region_availability"] == {}:
                    ra_list.pop("region_availability")

                # If "ad_availabilities" is an empty dictionary, remove it.
                if "ad_availabilities" in ra_list and len(ra_list["ad_availabilities"]) == 0:
                    ra_list.pop("ad_availabilities")
                
                # 4) Build the new structure
                quotas_with_ra.append(ra_list)

            final_data.append({
                "shape": shape_name,
                "region": region_name,
                "capacity": capacity,
                "quotas": quotas_with_ra
            })

        return final_data


