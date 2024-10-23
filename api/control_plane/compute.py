
from cachetools import TTLCache

from api.exceptions import RecipeError
from api.sdk.oci_dao import OciIdentityDao, OciComputeDao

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
