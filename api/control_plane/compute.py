# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from cachetools import TTLCache

from api.sdk.oci_dao import OciComputeDao, OciIdentityDao, OciLimitsDao
from project import settings

logger = logging.getLogger("control")


class ComputeInterface:
    cache = TTLCache(maxsize=10, ttl=60)

    @classmethod
    def get_availability_domains(cls):
        ad_list = cls.cache.get("ad_list")
        if ad_list:
            return ad_list

        ad_list = OciIdentityDao.get_availability_domains()
        cls.cache["ad_list"] = ad_list
        return ad_list

    @classmethod
    def is_shape_reporting_gpus(cls, shape_name):
        gpus = cls.get_shape_gpu_count(shape_name=shape_name)
        return gpus > 0

    @classmethod
    def get_shape_gpu_count(cls, shape_name):
        shape = cls.get_shape_for_name(shape_name=shape_name)
        if shape and shape.gpus:
            return shape.gpus

        return 0

    @classmethod
    def get_shape_for_name(cls, shape_name):
        shape_map = cls.get_compute_shapes_map()
        shape = shape_map.get(shape_name)
        return shape

    @classmethod
    def get_compute_shapes(cls):
        shape_list = cls.cache.get("shape_list")
        if shape_list:
            return shape_list

        shape_list = OciComputeDao.get_compute_shapes()
        cls.cache["shape_list"] = shape_list
        return shape_list

    @classmethod
    def get_compute_shapes_map(cls):
        shape_map = cls.cache.get("shape_map")
        if shape_map:
            return shape_map

        shape_map = {}
        for shape_record in cls.get_compute_shapes():
            shape_name = shape_record.shape
            shape_map[shape_name] = shape_record

        cls.cache["shape_map"] = shape_map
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
        report = {"shape": shape_name, "total": 0, "where": availability}

        if shape is None:
            return report

        ocpus = shape.ocpus
        memory_in_gbs = shape.memory_in_gbs
        availability_domains = cls.get_availability_domains()
        total = 0

        for ad in availability_domains:
            results = OciComputeDao.get_capacity_report(
                shape_name=shape_name, ocpus=ocpus, memory_in_gbs=memory_in_gbs, availability_domain=ad.name
            )

            available_list = results.shape_availabilities
            for available in available_list:
                # sometimes available_count is null but the availability_status is AVAILABLE
                # so we can assume at least one is available
                if available.availability_status is None:
                    total += 0
                    record = {
                        "availability_domain": ad.name,
                        "availability_status": None,
                        "count": 0,
                        "error_message": "availability_status was null -> potential policy issue with tenancy",
                    }
                elif available.available_count is None and available.availability_status == "AVAILABLE":
                    total += 1
                    record = {
                        "availability_domain": ad.name,
                        "availability_status": available.availability_status,
                        "count": 1,
                        "error_message": (
                            "count was null but availability_status was AVAILABLE "
                            "so marking count as at least 1 available"
                        ),
                    }
                elif available.available_count is None and available.availability_status != "AVAILABLE":
                    total += 0
                    record = {
                        "availability_domain": ad.name,
                        "availability_status": available.availability_status,
                        "count": 0,
                        "error_message": (
                            "count was null and availability_status was not AVAILABLE so marking count as 0 available"
                        ),
                    }
                else:
                    total += available.available_count
                    record = {
                        "availability_domain": ad.name,
                        "availability_status": available.availability_status,
                        "count": available.available_count,
                        "error_message": "None",
                    }

                availability.append(record)

        report["total"] = total
        return report

    @classmethod
    def get_compute_limits(cls):
        """
        Gets all compute limit definitions
        """
        compute_limits = cls.cache.get("compute_limits")
        if compute_limits:
            return compute_limits

        compute_limits = OciLimitsDao.list_compute_limit_values()
        cls.cache["compute_limits"] = compute_limits
        return compute_limits

    @classmethod
    def get_specific_compute_limit_values(cls, limit_name):
        compute_limits = cls.get_compute_limits()
        limit_values = []
        for limit in compute_limits:
            if limit.name == limit_name:
                limit_values.append(limit)
        return limit_values

    @classmethod
    def get_gpu_shape_availability_report(cls):
        """
        Retrieves spot availability for all shapes that have GPUs
        """

        gpu_report = []
        shapes_map = cls.get_compute_shapes_map()
        for key, shape in shapes_map.items():
            if shape.gpus is not None and shape.gpus > 0:
                logger.debug(f"get_gpu_shape_availability_report / {key}")
                entry = cls.get_shape_availability_report(key)
                gpu_report.append(entry)

        return gpu_report

    @classmethod
    def get_gpu_shapes(cls):
        shape_list = cls.cache.get("shape_list")
        if shape_list:
            return shape_list

        shape_list = OciComputeDao.get_compute_shapes()
        cls.cache["shape_list"] = shape_list

        # Filter the shape_list to only include shapes with gpus not None and > 0.
        gpu_shapes = [shape for shape in shape_list if shape.gpus is not None and shape.gpus > 0]

        return gpu_shapes

    @classmethod
    def get_quota_and_capacity_for_gpu_shapes(cls):
        output = []
        # get all GPU shapes
        gpu_shapes = cls.get_gpu_shapes()
        # for each GPU Shape:
        for gpu_shape in gpu_shapes:
            capacity = cls.get_shape_availability_report(gpu_shape.shape)
            shape_limits = []

            for limit_name in gpu_shape.quota_names:
                limit_values = cls.get_specific_compute_limit_values(limit_name)
                if len(limit_values) == 0:
                    logger.error(
                        f"Skipping quota-name: {limit_name} since no compute limit values could be found for it"
                    )
                    resource_availability = {
                        "limit_name": limit_name,
                        "limit_scope": None,
                        "region_availability": None,
                        "ad_availabilities": None,
                        "error_message": "Limit not found",
                    }
                else:
                    resource_availability = OciLimitsDao.get_resource_availabilities_for_shape(
                        limit_values, settings.REGION_NAME
                    )
                shape_limits.append(resource_availability)

            output.append(
                {"shape": gpu_shape.shape, "region": settings.REGION_NAME, "capacity": capacity, "quotas": shape_limits}
            )
        return output
