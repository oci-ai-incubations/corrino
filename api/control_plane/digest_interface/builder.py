# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""``Digest`` builder methods, factored out of ``digest.py``.

``Digest`` carries ~30 ``recipe_key_*`` / ``manifest_key_*`` class constants
plus a couple dozen accessors. Mixed in among those is a separate concern:
**building per-feature descriptor dicts** that get merged into the deployment
"internals" the manifest templates render against.

Those builder methods all share one shape:

  - parameters: ``self`` + a piece of the recipe and either ``internals``
    (the dict they mutate) or a per-volume/per-quota sub-dict
  - body: read fields off the input via ``self.recipe_key_*`` constants,
    derive values, write them under ``self.manifest_key_*`` keys
  - return: either ``None`` (mutating ``internals`` in place) or a small
    descriptor dict the caller appends to a list

They don't change ``Digest`` state, just produce descriptors keyed off
``Digest``'s constants — so they live cleanly as a mixin.

:class:`DigestBuilderMixin` is intended to be inherited only by
:class:`api.control_plane.digest.Digest`. Splitting it out lets ``digest.py``
shrink and keeps related builders together, with no change to the public
API (callers still see ``self.build_team_desc(...)`` etc.).
"""

from api.control_plane import SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING
from api.exceptions import InvalidProbeTypeError, RecipeError
from project.settings import PROBE_DEFAULTS, PROMETHEUS_NAMESPACE
from utils.utils_json import DictUtil


class DigestBuilderMixin:
    """Builder methods for per-feature ``internals`` / descriptor dicts.

    All methods rely on the ``recipe_key_*`` / ``manifest_key_*`` constants
    and helper methods defined on :class:`Digest`. They're written as methods
    on a mixin so attribute lookup on a ``Digest`` instance walks the MRO
    and finds those names on the concrete class.
    """

    # -------------------------------------------------------
    # Team builders
    # -------------------------------------------------------

    def build_team_desc(self, value, internals):
        """Process team object data and build team description with properties."""
        quotas = []
        resource_flavors = []
        covered_resources = []
        team_name = value.get(self.recipe_key_team_object_team_name, "undefined_team_name").lower()
        namespace_name = f"{team_name}-namespace"
        cohort_name = f"{team_name}-cohort"
        cluster_queue_name = f"{team_name}-cluster-queue"
        local_queue_name = f"{team_name}-local-queue"
        priority_class_name = f"{team_name}-priority-class"

        internals[self.manifest_key_team_namespace_name] = namespace_name
        internals[self.manifest_key_team_cohort_name] = cohort_name
        internals[self.manifest_key_team_cluster_queue_name] = cluster_queue_name
        internals[self.manifest_key_team_local_queue_name] = local_queue_name
        internals[self.recipe_key_team_object_team_name] = team_name
        internals[self.recipe_key_team_object_quotas_array_key] = quotas
        internals[self.manifest_key_team_resource_flavors_array_key] = resource_flavors
        internals[self.recipe_key_team_object_priority_threshold] = value.get(
            self.recipe_key_team_object_priority_threshold, 100
        )
        internals[self.manifest_key_team_priority_class_name] = priority_class_name

        team_quotas = value.get(self.recipe_key_team_object_quotas_array_key, [])
        for quota in team_quotas:
            specific_quota = self.build_team_quota_desc(quota)
            quotas.append(specific_quota)

        # Build covered resources list with consistent ordering
        self.build_team_covered_resources_desc(team_quotas, covered_resources)
        internals[self.manifest_key_team_covered_resources_array_key] = covered_resources

        for _shape_name, resource_flavor in SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING.items():
            resource_flavor_desc = self.build_team_resource_flavor_desc(resource_flavor)
            resource_flavors.append(resource_flavor_desc)

    def build_team_info_desc(self, value, internals):
        """Process team info object data and build team info description with properties."""
        team_name = value.get(self.recipe_key_team_info_object_team_name, "undefined_team_name")
        namespace_name = f"{team_name}-namespace"
        local_queue_name = f"{team_name}-local-queue"

        internals[self.manifest_key_use_team] = True
        internals[self.recipe_key_team_info_object_team_name] = team_name
        internals[self.manifest_key_team_local_queue_name] = local_queue_name
        internals[self.manifest_key_team_namespace_name] = namespace_name

    def build_team_covered_resources_desc(self, quotas: list[dict], covered_resources: list[str]):
        """Build ``covered_resources`` in a fixed, predictable order matching template rendering.

        This ensures the order in ``coveredResources`` matches the order in the
        resources section of the manifest.
        """
        # Group resource field prefixes
        cpu_fields = [field for field in self.team_resource_fields if field.startswith("cpu_")]
        mem_fields = [field for field in self.team_resource_fields if field.startswith("mem_")]
        gpu_fields = [field for field in self.team_resource_fields if field.startswith("gpu_")]

        # Check for each resource type in order
        if any(any(k in quota for k in cpu_fields) for quota in quotas):
            covered_resources.append("cpu")

        if any(any(k in quota for k in mem_fields) for quota in quotas):
            covered_resources.append("memory")

        if any(any(k in quota for k in gpu_fields) for quota in quotas):
            covered_resources.append("nvidia.com/gpu")

    def build_team_quota_desc(self, quota: dict):
        shape_name = quota.get("shape_name")  # Required field

        # Create the result with the shape_name and add a resource_flavor field
        result = {"shape_name": shape_name}

        # Add the entire resource_flavor object if shape exists in the mapping
        if shape_name and shape_name in SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING:
            result["resource_flavor"] = SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING[shape_name]

        # Add all resource fields in the defined order if they exist in the quota
        for field in self.team_resource_fields:
            if field in quota:
                result[field] = quota.get(field)

        return result

    def build_team_resource_flavor_desc(self, resource_flavor: dict):
        result = {"name": resource_flavor.get("name"), "instance_type": resource_flavor.get("instance_type")}
        return result

    # -------------------------------------------------------
    # Volume / PVC builders
    # -------------------------------------------------------

    def build_output_volume_desc(self, volume, volume_number):
        volume.get(self.recipe_key_object_storage_par)
        bucket_name = volume.get(self.recipe_key_object_storage_bucket_name)
        mount_location = volume.get(self.recipe_key_object_storage_mount_location)
        volume_size = volume.get(self.recipe_key_object_storage_volume_size)
        volume_size_units = f"{volume[self.recipe_key_object_storage_volume_size]}Gi"
        volume_name = f"recipe-{self.get_canonical_name()}-vol-{volume_number}"
        include_list = volume.get(self.recipe_key_object_storage_include_filter)
        exclude_list = volume.get(self.recipe_key_object_storage_exclude_filter)

        # command: ["/bin/sh","-c"]
        # args: ["oci os object bulk-upload --bucket-name {{ output_volume.bucket_name }}
        #        --src-dir {{ output_volume.mount_location|safe }} --no-overwrite"]

        init_container_mount_location = self.get_pod_utility_mount_location(mount_location, is_for_cli=True)

        image_uri = self.get_pod_utility_image_uri()
        container_command = ["/bin/sh", "-c"]

        args = (
            f"oci os object bulk-upload --bucket-name {bucket_name} "
            f"--src-dir {init_container_mount_location} --no-overwrite"
        )

        if include_list and exclude_list:
            raise RecipeError("oci os object bulk-upload / --include and --exclude parameters cannot both be provided")

        if include_list:
            for include in include_list:
                args = f"{args} --include {include}"

        if exclude_list:
            for exclude in exclude_list:
                args = f"{args} --exclude {exclude}"

        container_args = [args]

        descriptor = {
            self.manifest_key_container_image: image_uri,
            self.manifest_key_container_command: container_command,
            self.manifest_key_container_args: container_args,
            self.manifest_key_init_container_mount_location: init_container_mount_location,
            self.recipe_key_object_storage_bucket_name: bucket_name,
            self.recipe_key_object_storage_mount_location: mount_location,
            self.recipe_key_object_storage_volume_size: volume_size,
            self.recipe_key_object_storage_volume_size_w_units: volume_size_units,
            self.recipe_key_object_storage_volume_name: volume_name,
        }

        return descriptor

    def build_file_system_desc(self, volume, volume_number):
        file_system_id = volume.get(self.recipe_key_file_system_ocid)
        mount_target_id = volume.get(self.recipe_key_mount_target_ocid)
        mount_location = volume.get(self.recipe_key_object_storage_mount_location)
        volume_size = volume.get(self.recipe_key_object_storage_volume_size)
        volume_size_units = f"{volume[self.recipe_key_object_storage_volume_size]}Gi"
        volume_name = f"recipe-{self.get_canonical_name()}-vol-{volume_number}"
        pv_name = f"recipe-{self.get_canonical_name()}-pv-{volume_number}"
        pvc_name = f"recipe-{self.get_canonical_name()}-pvc-{volume_number}"

        descriptor = {
            self.recipe_key_file_system_ocid: file_system_id,
            self.recipe_key_mount_target_ocid: mount_target_id,
            self.recipe_key_object_storage_mount_location: mount_location,
            self.recipe_key_object_storage_volume_size: volume_size,
            self.recipe_key_object_storage_volume_size_w_units: volume_size_units,
            self.recipe_key_object_storage_volume_name: volume_name,
            self.recipe_key_persistent_volume_name: pv_name,
            self.recipe_key_persistent_volume_claim_name: pvc_name,
            self.recipe_key_volume_handle_name: None,  # populated by ClusterInterface
        }
        return descriptor

    def build_node_path_volume_desc(self, volume, volume_number):
        volume_name = f"recipe-{self.get_canonical_name()}-vol-{volume_number}"
        node_path = volume.get(self.recipe_key_recipe_node_directory_path)
        mount_location = volume.get(self.recipe_key_object_storage_mount_location)
        descriptor = {
            self.recipe_key_object_storage_volume_name: volume_name,
            self.recipe_key_object_storage_mount_location: mount_location,
            self.recipe_key_recipe_node_directory_path: node_path,
        }
        return descriptor

    def build_pvc_desc(self, pvc):
        """Build PVC descriptor for persistent volume claims."""
        name = pvc.get(self.recipe_key_pvc_name)
        mount_location = pvc.get(self.recipe_key_pvc_mount_location)
        volume_size = pvc.get(self.recipe_key_pvc_volume_size)
        volume_size_units = f"{volume_size}Gi"

        descriptor = {
            self.recipe_key_pvc_name: name,
            self.recipe_key_pvc_mount_location: mount_location,
            self.recipe_key_pvc_volume_size: volume_size,
            self.recipe_key_pvc_volume_size_w_units: volume_size_units,
        }
        return descriptor

    def build_input_volume_desc(self, volume, volume_number):
        par_url = volume.get(self.recipe_key_object_storage_par)
        bucket_name = volume.get(self.recipe_key_object_storage_bucket_name)
        mount_location = volume.get(self.recipe_key_object_storage_mount_location)
        volume_size = volume.get(self.recipe_key_object_storage_volume_size)
        volume_size_units = f"{volume[self.recipe_key_object_storage_volume_size]}Gi"
        volume_name = f"recipe-{self.get_canonical_name()}-vol-{volume_number}"
        include_list = volume.get(self.recipe_key_object_storage_include_filter)
        exclude_list = volume.get(self.recipe_key_object_storage_exclude_filter)

        # -down
        # -dest
        # /Users/cdowns/work/dev/corrino/corrino-django/tmp
        # -par
        # https://objectstorage.us-ashburn-1.oraclecloud.com/p/0AC2S9JWPhV0MqEKQeBzthGIW7sjLaJPo-vtIa7kkZ699Y9J4m7CMOWySOBPx1yB/n/iduyx1qnmway/b/corrino-logs/o/
        # -include
        # env

        container_command = ["/bin/sh", "-c"]

        if par_url:
            image_uri = self.get_pod_utility_image_uri()
            util_mount = self.get_pod_utility_mount_location(mount_location, is_for_cli=False)
            args = (
                f"python3 -m object_storage_utility --download --dest-dir {util_mount} "
                f"--pre-authenticated-request {par_url}"
            )

            if include_list:
                for include in include_list:
                    args = f"{args} --include {include}"

            if exclude_list:
                for exclude in exclude_list:
                    args = f"{args} --exclude {exclude}"

            container_args = [args]

        # command: ["/bin/sh", "-c"]
        # args: ["oci os object bulk-download --bucket-name {{ input_volume.bucket_name }}
        # --dest-dir /oracle{{ input_volume.mount_location|safe }}  --overwrite"]

        else:
            image_uri = self.get_pod_utility_image_uri()
            util_mount = self.get_pod_utility_mount_location(mount_location, is_for_cli=True)
            args = f"oci os object bulk-download --bucket-name {bucket_name} --dest-dir {util_mount} --overwrite"

            if include_list and exclude_list:
                raise RecipeError(
                    "oci os object bulk-download / --include and --exclude parameters cannot both be provided"
                )

            if include_list:
                for include in include_list:
                    args = f"{args} --include {include}"

            if exclude_list:
                for exclude in exclude_list:
                    args = f"{args} --exclude {exclude}"

            container_args = [args]

        descriptor = {
            self.manifest_key_container_image: image_uri,
            self.manifest_key_container_command: container_command,
            self.manifest_key_container_args: container_args,
            self.manifest_key_init_container_mount_location: util_mount,
            self.recipe_key_object_storage_bucket_name: bucket_name,
            self.recipe_key_object_storage_mount_location: mount_location,
            self.recipe_key_object_storage_volume_size: volume_size,
            self.recipe_key_object_storage_volume_size_w_units: volume_size_units,
            self.recipe_key_object_storage_volume_name: volume_name,
        }

        return descriptor

    # -------------------------------------------------------
    # Inference-gateway builder
    # -------------------------------------------------------

    def build_inference_gateway_internals(self, internals: dict, params: dict):
        internals[self.inference_gateway] = dict()
        api_key = params.get(self.inference_gateway_api_key, "")
        if api_key:
            internals[self.inference_gateway_api_key_enabled] = True
        internals[self.inference_gateway][self.inference_gateway_url_path] = params.get(
            self.inference_gateway_url_path, "/"
        )
        internals[self.inference_gateway][self.inference_gateway_api_key] = api_key
        internals[self.inference_gateway][self.inference_gateway_model_name] = params.get(
            self.inference_gateway_model_name, ""
        )

    # -------------------------------------------------------
    # Autoscaling builders
    # -------------------------------------------------------

    def build_node_autoscaling_internals(self, internals: dict, params: dict):
        # Won't mess with node counts if not provided, just set to node pool size
        default_pool_size = self.get_recipe().get(self.recipe_key_recipe_node_pool_size)
        internals[self.recipe_key_node_autoscaling_min_nodes] = params.get(
            self.recipe_key_node_autoscaling_min_nodes, default_pool_size
        )
        internals[self.recipe_key_node_autoscaling_max_nodes] = params.get(
            self.recipe_key_node_autoscaling_max_nodes, default_pool_size
        )

    def build_pod_autoscaling_internals(self, internals: dict, params: dict):
        internals[self.recipe_key_pod_autoscaling_scaler_type] = params.get(
            self.recipe_key_pod_autoscaling_scaler_type, "prometheus"
        )

        replica_count = self.get_recipe().get(self.recipe_key_recipe_replica_count, 1)
        internals[self.recipe_key_pod_autoscaling_min_replicas] = params.get(
            self.recipe_key_pod_autoscaling_min_replicas, replica_count
        )
        # If autoscaling is set and no maximum is given, assume that user wants to autoscale.
        internals[self.recipe_key_pod_autoscaling_max_replicas] = params.get(
            self.recipe_key_pod_autoscaling_max_replicas, replica_count * 4
        )

        internals[self.recipe_key_pod_autoscaling_threshold] = params.get(
            self.recipe_key_pod_autoscaling_threshold, 0.5
        )
        internals[self.recipe_key_pod_autoscaling_cooldown] = params.get(self.recipe_key_pod_autoscaling_cooldown, 60)
        internals[self.recipe_key_pod_autoscaling_polling_interval] = params.get(
            self.recipe_key_pod_autoscaling_polling_interval, 15
        )
        internals[self.recipe_key_pod_autoscaling_server_address] = params.get(
            self.recipe_key_pod_autoscaling_server_address,
            f"http://prometheus-server.{PROMETHEUS_NAMESPACE}.svc.cluster.local",
        )
        internals[self.recipe_key_pod_autoscaling_stabil_window_down] = params.get(
            self.recipe_key_pod_autoscaling_stabil_window_down, 180
        )
        internals[self.recipe_key_pod_autoscaling_scaling_period_down] = params.get(
            self.recipe_key_pod_autoscaling_scaling_period_down, 90
        )
        internals[self.recipe_key_pod_autoscaling_stabil_window_up] = params.get(
            self.recipe_key_pod_autoscaling_stabil_window_up, 120
        )
        internals[self.recipe_key_pod_autoscaling_scaling_period_up] = params.get(
            self.recipe_key_pod_autoscaling_scaling_period_up, 60
        )

        # Several params will be used to construct query if necessary, so assign to vars.
        # TODO: Currently not supported. Changing the metric breaks the default query, which
        # is well tested. Users can either tune parameters or pass a custom query.
        # metric = params.get(self.recipe_key_pod_autoscaling_metric, "vllm:e2e_request_latency_seconds_bucket")
        metric = "vllm:e2e_request_latency_seconds_bucket"
        timespan = params.get(self.recipe_key_pod_autoscaling_metrics_timespan, "5m")
        service_name = internals.get("recipe_service_name")
        internals[self.recipe_key_pod_autoscaling_metric] = metric
        internals[self.recipe_key_pod_autoscaling_metrics_timespan] = timespan
        # TODO: This is a little nasty and may work better as a builder or something.
        query = f'1 - (sum(rate({metric}{{le="5.0", instance=~"{service_name}.*"}}[{timespan}])) / sum(rate({metric}{{le="+Inf", instance=~"{service_name}.*"}}[{timespan}])))'  # noqa: E501
        internals[self.recipe_key_pod_autoscaling_query] = params.get(self.recipe_key_pod_autoscaling_query, query)

    # -------------------------------------------------------
    # Probe builder
    # -------------------------------------------------------

    def build_liveness_startup_internals(self, internals: dict, params: dict, probe="startup"):
        if probe not in ("startup", "liveness", "readiness"):
            raise InvalidProbeTypeError(f"Probe: {probe} not supported. Only 'startup' and 'liveness' allowed.")
        # Populate the correct key based on probe type.
        failure_threshold_key = self.get_probe_variable(probe, "failure_threshold")
        path_key = self.get_probe_variable(probe, "path")
        port_key = self.get_probe_variable(probe, "port")
        scheme_key = self.get_probe_variable(probe, "scheme")
        initial_delay_seconds_key = self.get_probe_variable(probe, "initial_delay_seconds")
        period_seconds_key = self.get_probe_variable(probe, "period_seconds")
        success_threshold_key = self.get_probe_variable(probe, "success_threshold")
        timeout_seconds_key = self.get_probe_variable(probe, "timeout_seconds")

        # Make deepcopy so we don't change project settings.
        defaults = {}
        DictUtil.merge_dictionaries(defaults, PROBE_DEFAULTS)
        internals[failure_threshold_key] = params.get(failure_threshold_key, defaults[probe]["failure_threshold"])
        internals[path_key] = params.get(path_key, defaults["path"])
        internals[port_key] = params.get(port_key, defaults["port"])
        internals[scheme_key] = params.get(scheme_key, defaults["scheme"])
        internals[initial_delay_seconds_key] = params.get(
            initial_delay_seconds_key, defaults[probe]["initial_delay_seconds"]
        )
        internals[period_seconds_key] = params.get(period_seconds_key, defaults[probe]["period_seconds"])
        internals[success_threshold_key] = params.get(success_threshold_key, defaults[probe]["success_threshold"])
        internals[timeout_seconds_key] = params.get(timeout_seconds_key, defaults[probe]["timeout_seconds"])
