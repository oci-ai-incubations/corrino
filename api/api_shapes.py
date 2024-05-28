import logging

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.oci_dao import OciComputeDao
from utils.utils_json_encoder import CustomJSONEncoder
from utils.utils_performance import performance

logger = logging.getLogger("app")

class ShapeSerializer(serializers.Serializer):
    """
    https://stackoverflow.com/questions/45532965/django-rest-framework-serializer-without-a-model
    """

    kwargs_custom_encoder = {'binary':True, 'encoder': CustomJSONEncoder}

    baseline_ocpu_utilizations = serializers.JSONField()
    billing_type = serializers.CharField()
    gpu_description = serializers.CharField()
    gpus = serializers.IntegerField()
    is_billed_for_stopped_instance = serializers.BooleanField()
    is_flexible = serializers.BooleanField()
    is_live_migration_supported = serializers.BooleanField()
    is_subcore = serializers.BooleanField()
    local_disk_description = serializers.CharField()
    local_disks = serializers.IntegerField()
    local_disks_total_size_in_gbs = serializers.IntegerField()
    max_vnic_attachments = serializers.IntegerField()
    memory_in_gbs  = serializers.FloatField()
    min_total_baseline_ocpus_required = serializers.IntegerField()
    network_ports = serializers.IntegerField()
    networking_bandwidth_in_gbps  = serializers.FloatField()
    ocpus = serializers.FloatField()
    # platform_config_options = serializers.JSONField(**kwargs_custom_encoder)
    platform_config_options = None
    processor_description = serializers.CharField()
    quota_names =serializers.JSONField()
    rdma_bandwidth_in_gbps = serializers.FloatField()
    rdma_ports = serializers.IntegerField()
    # recommended_alternatives = serializers.JSONField(**kwargs_custom_encoder)
    recommended_alternatives = None
    # resize_compatible_shapes = serializers.JSONField(**kwargs_custom_encoder)
    resize_compatible_shapes = None
    shape = serializers.CharField()


    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class ShapeViewSet(viewsets.ViewSet):
    """
    A simple ViewSet for listing or retrieving data.
    """

    permission_classes = [IsAuthenticated]

    @performance(label='ShapeViewSet', log_info=True, emit_metric=True)
    def list(self, request):

        data = OciComputeDao.get_compute_shapes()
        serializer = ShapeSerializer(data, many=True)
        return Response(serializer.data)

