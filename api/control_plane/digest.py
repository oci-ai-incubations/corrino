# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
import re
from copy import deepcopy
from graphlib import TopologicalSorter

from django.conf import settings

from api.control_plane import MIG_MAX_PODS_PER_NODE, SHAPE_NAME_TO_RESOURCE_FLAVOR_MAPPING
from api.control_plane.configurations import RDMA_SHAPES
from api.exceptions import CommandVersionNotSupportedError, InvalidProbeTypeError, RecipeError
from project.settings import PROBE_DEFAULTS, PROMETHEUS_NAMESPACE
from utils import Cmd
from utils.utils_json import DictUtil

logger = logging.getLogger("control")


class Digest(Cmd):
    """
    Command pattern.
    """

    recipe_key = "recipe"

    recipe_key_deployment_name = "deployment_name"
    recipe_key_canonical_name = "canonical_name"

    recipe_key_recipe_id = "recipe_id"

    recipe_key_recipe_compartment_ocid = "recipe_compartment_ocid"

    # Recipe Modes
    recipe_key_recipe_mode = "recipe_mode"
    recipe_key_recipe_mode_job = "job"
    recipe_key_recipe_mode_service = "service"
    recipe_key_recipe_mode_update = "update"
    recipe_key_recipe_mode_shared_pool = "shared_node_pool"
    recipe_key_recipe_mode_team = "team"
    recipe_key_deployment_group = "deployment_group"

    # Deployment group keys
    recipe_key_depends_on = "depends_on"
    recipe_key_exports = "exports"

    # Valid recipe modes
    recipe_valid_modes = [
        recipe_key_recipe_mode_job,
        recipe_key_recipe_mode_service,
        recipe_key_recipe_mode_update,
        recipe_key_recipe_mode_shared_pool,
        recipe_key_recipe_mode_team,
    ]

    recipe_key_recipe_directive = "directive"
    recipe_key_recipe_commission = "commission"
    recipe_key_recipe_decommission = "decommission"
    recipe_key_recipe_steps = "steps"

    recipe_key_service_endpoint_object = "service_endpoint"
    recipe_key_service_endpoint_object_prop_use_lb = "dedicated_load_balancer"
    recipe_key_service_endpoint_object_prop_domain = "domain"
    recipe_key_service_endpoint_domain = "service_endpoint_domain"
    data_key_assigned_service_endpoint = "assigned_service_endpoint"
    # Static override for the subdomain part of the service endpoint
    recipe_key_service_endpoint_subdomain = "service_endpoint_subdomain"

    # For when the pod subnet is different than the worker node subnet as is the case
    # with oci-oke-hpc.
    recipe_key_recipe_worker_subnet_nsg_ocid = "recipe_worker_subnet_nsg_ocid"
    recipe_key_recipe_pod_subnet_ocid = "recipe_pod_subnet_ocid"
    recipe_key_recipe_pod_subnet_nsg_ocid = "recipe_pod_subnet_nsg_ocid"

    recipe_key_recipe_replica_count = "recipe_replica_count"
    recipe_key_recipe_node_shape = "recipe_node_shape"
    recipe_key_recipe_max_pods_per_node = "recipe_max_pods_per_node"

    recipe_key_recipe_flex_shape_ocpu_count = "recipe_flex_shape_ocpu_count"
    recipe_key_recipe_flex_shape_memory_size_in_gbs = "recipe_flex_shape_memory_size_in_gbs"

    recipe_key_recipe_container_image_uri = "recipe_image_uri"
    recipe_key_recipe_container_command = "recipe_container_command"
    recipe_key_recipe_host_port = "recipe_host_port"
    recipe_key_recipe_container_port = "recipe_container_port"

    # Additional ingress
    recipe_key_recipe_disable_ingress = "recipe_disable_ingress"
    recipe_key_recipe_additional_ingress_ports = "recipe_additional_ingress_ports"
    recipe_key_ingress_port_rewrite_target = "rewrite_target"
    recipe_key_recipe_ingress_rewrite_target = "recipe_ingress_rewrite_target"
    recipe_key_recipe_ingress_proxy_body_size = "recipe_ingress_proxy_body_size"

    recipe_key_recipe_container_env = "recipe_container_env"
    recipe_key_recipe_container_env_key = "key"
    recipe_key_recipe_container_env_value = "value"
    recipe_key_recipe_container_args = "recipe_container_command_args"
    recipe_key_recipe_container_command_use_shell = "recipe_container_command_use_shell"

    recipe_key_input_object_storage = "input_object_storage"
    recipe_key_input_object_storage_enabled = "input_object_storage_enabled"
    recipe_key_output_object_storage = "output_object_storage"
    recipe_key_output_object_storage_enabled = "output_object_storage_enabled"
    recipe_key_object_storage_par = "par"
    recipe_key_object_storage_bucket_name = "bucket_name"
    recipe_key_object_storage_mount_location = "mount_location"
    recipe_key_object_storage_volume_size = "volume_size_in_gbs"
    recipe_key_object_storage_volume_size_w_units = "volume_size_in_gbs_with_units"
    recipe_key_object_storage_volume_name = "volume_name"
    recipe_key_object_storage_include_filter = "include"
    recipe_key_object_storage_exclude_filter = "exclude"

    # PVC keys
    recipe_key_pvcs = "pvcs"
    recipe_key_pvcs_volumes = "volumes"
    recipe_key_pvcs_retain_after_undeploy = "retain_after_undeploy"
    recipe_key_pvc_name = "name"
    recipe_key_pvc_mount_location = "mount_location"
    recipe_key_pvc_volume_size = "volume_size_in_gbs"
    recipe_key_pvc_volume_size_w_units = "volume_size_in_gbs_with_units"

    # ConfigMap keys
    recipe_key_configmaps = "recipe_configmaps"
    recipe_key_secret_mounts = "recipe_secret_mounts"  # noqa: S105 — field name, not a credential

    # Security context keys
    recipe_key_recipe_storage_group_id = "recipe_storage_group_id"

    # Host path volume keys
    recipe_key_recipe_local_filesystem = "local_filesystem"
    recipe_key_recipe_node_directory_path = "node_directory_path"

    recipe_key_file_storage = "input_file_system"
    recipe_key_filesystems_enabled = "file_storage_enabled"
    recipe_key_file_system_ocid = "file_system_ocid"
    recipe_key_mount_target_ocid = "mount_target_ocid"
    recipe_key_persistent_volume_name = "pv_name"
    recipe_key_persistent_volume_claim_name = "pvc_name"
    recipe_key_volume_handle_name = "volume_handle"

    recipe_key_recipe_node_pool_size = "recipe_node_pool_size"
    recipe_key_recipe_node_boot_volume_size_in_gbs = "recipe_node_boot_volume_size_in_gbs"
    recipe_key_bypass_node_pool_provisioning = "bypass_node_pool_provisioning"
    recipe_key_recipe_node_selector_arch = "recipe_node_selector_arch"
    recipe_key_recipe_node_image_ocid = "recipe_node_image_ocid"  # custom machine images to be passed
    recipe_key_recipe_availability_domain = "recipe_availability_domain"
    recipe_key_recipe_public_ssh_key = "recipe_public_ssh_key"

    # Inference gateway is an object to put many models behind a single endpoint
    recipe_key_inference_gateway = "recipe_inference_gateway"
    # internal helpers
    inference_gateway = "inference_gateway"  # outer dict key
    inference_gateway_api_key_enabled = "inference_gateway_api_key_enabled"
    # inner dict keys
    inference_gateway_enabled = "inference_gateway_enabled"
    inference_gateway_url_path = "url_path"
    inference_gateway_api_key = "api_key"
    inference_gateway_model_name = "model_name"

    # Multi-node keys
    recipe_multinode_num_nodes_to_use_from_shared_pool = "multinode_num_nodes_to_use_from_shared_pool"
    recipe_multinode_rdma_enabled_in_pool = "multinode_rdma_enabled_in_shared_pool"

    # Secrets keys
    recipe_key_container_secret = "recipe_container_secret_name"  # noqa: S105 — field name, not a credential
    recipe_key_environment_secrets = "recipe_environment_secrets"

    # Validation Keys
    recipe_key_skip_capacity_validation = "skip_capacity_validation"
    recipe_key_skip_quota_validation = "skip_quota_validation"

    # Team Keys
    manifest_key_team_cohort_name = "cohort_name"
    manifest_key_team_namespace_name = "team_namespace_name"
    manifest_key_team_local_queue_name = "team_local_queue_name"
    manifest_key_team_cluster_queue_name = "team_cluster_queue_name"
    manifest_key_team_priority_class_name = "team_priority_class_name"
    manifest_key_team_resource_flavors_array_key = "resource_flavors"
    manifest_key_team_covered_resources_array_key = "covered_resources"
    manifest_key_use_team = (
        "recipe_use_team"  # used when recipe is not creating a team but using one that already exists
    )
    ## Recipe Team Object Keys
    recipe_key_team_object_key = "team"
    recipe_key_team_object_team_name = "team_name"
    recipe_key_team_object_quotas_array_key = "quotas"
    recipe_key_team_object_priority_threshold = "priority_threshold"
    ## Recipe Team Info Object Keys
    recipe_key_team_info_object_key = "recipe_team_info"
    recipe_key_team_info_object_team_name = "team_name"

    # Shared node pool mode
    recipe_key_use_shared_node_pool = "recipe_use_shared_node_pool"
    recipe_key_use_shared_node_pool_selector = "recipe_shared_node_pool_selector"

    recipe_key_shared_node_pool_size = "shared_node_pool_size"
    recipe_key_shared_node_pool_shape = "shared_node_pool_shape"
    recipe_key_shared_node_pool_selector = "shared_node_pool_selector"
    recipe_key_shared_node_pool_boot_volume_size_in_gbs = "shared_node_pool_boot_volume_size_in_gbs"
    recipe_key_shared_node_pool_flex_shape_memory = "shared_node_pool_flex_shape_memory_size_in_gbs"
    recipe_key_shared_node_pool_flex_shape_ocpu_count = "shared_node_pool_flex_shape_ocpu_count"
    recipe_key_shared_node_pool_custom_node_selectors = "shared_node_pool_custom_node_selectors"

    # AI Enterprise
    recipe_key_shared_pool_enable_nvaie = "shared_pool_enable_nvaie"
    recipe_key_shared_pool_use_instance_pool = "shared_pool_use_instance_pool"

    # MIG resources
    recipe_key_shared_node_pool_mig_config = "shared_node_pool_mig_config"
    recipe_key_mig_resource_request = "mig_resource_request"
    recipe_key_internal_mig_resource = "nvidia_mig_resource_request"

    # Generic node resources
    recipe_key_recipe_node_labels = "recipe_node_labels"
    recipe_key_recipe_node_name = "recipe_node_name"
    recipe_key_recipe_node_pool_name = "recipe_node_pool_name"

    # Prometheus
    recipe_key_recipe_prometheus_enabled = "recipe_prometheus_enabled"

    # Node autoscaling
    recipe_key_recipe_node_autoscaling_enabled = "recipe_node_autoscaling_enabled"
    recipe_key_node_autoscaling_params = "recipe_node_autoscaling_params"
    recipe_key_node_autoscaling_min_nodes = "min_nodes"
    recipe_key_node_autoscaling_max_nodes = "max_nodes"

    # Additional ingress annotations
    recipe_key_recipe_additional_ingress_annotations = "recipe_additional_ingress_annotations"

    # Pod autoscaling
    recipe_key_recipe_pod_autoscaling_enabled = "recipe_pod_autoscaling_enabled"
    recipe_key_pod_autoscaling_params = "recipe_pod_autoscaling_params"
    recipe_key_pod_autoscaling_min_replicas = "min_replicas"
    recipe_key_pod_autoscaling_max_replicas = "max_replicas"
    recipe_key_pod_autoscaling_metric = "scaling_metric"
    recipe_key_pod_autoscaling_metrics_timespan = "collect_metrics_timespan"
    recipe_key_pod_autoscaling_threshold = "scaling_threshold"
    recipe_key_pod_autoscaling_cooldown = "scaling_cooldown"
    recipe_key_pod_autoscaling_polling_interval = "polling_interval"
    # Advanced
    recipe_key_pod_autoscaling_query = "query"
    recipe_key_pod_autoscaling_scaler_type = "scaler_type"
    recipe_key_pod_autoscaling_server_address = "server_address"
    recipe_key_pod_autoscaling_stabil_window_down = "stabilization_window_down"
    recipe_key_pod_autoscaling_scaling_period_down = "scaling_period_down"
    recipe_key_pod_autoscaling_stabil_window_up = "stabilization_window_up"
    recipe_key_pod_autoscaling_scaling_period_up = "scaling_period_up"

    # Startup, liveness, and readiness probes
    # names / params match kubernetes verbiage for these.
    # https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/

    # Liveness probes always run in background and check that pod is still alive.
    # If this fails, k8s kills container and restarts it (app stuck or in bad state).
    recipe_key_recipe_liveness_probe_enabled = "recipe_liveness_probe_enabled"
    recipe_key_liveness_probe_params = "recipe_liveness_probe_params"
    recipe_key_liveness_probe_failure_threshold = "failure_threshold"  # number of failures before marking pod "Failed"
    recipe_key_liveness_probe_path = "endpoint_path"  # Path to check (/health)
    recipe_key_liveness_probe_port = "port"  # Port to use for check
    recipe_key_liveness_probe_scheme = "scheme"  # Protocol such as HTTP or TCP
    recipe_key_liveness_probe_initial_delay_seconds = "initial_delay_seconds"  # Time before beginning probe
    recipe_key_liveness_probe_period_seconds = "period_seconds"  # Time between consecutive probes
    recipe_key_liveness_probe_success_threshold = "success_threshold"  # Num successful probes before declaring success
    # Timeout of call / request sent to "path" before failing current try (counts towards failure threshold)
    recipe_key_liveness_probe_timeout_seconds = "timeout_seconds"

    # Startup probes used for apps with a long startup / boot time
    # Prevents k8s from killing slow-starting containers too early
    # Gives app chance to fully initialize. Params are same as liveness.
    recipe_key_recipe_startup_probe_enabled = "recipe_startup_probe_enabled"
    recipe_key_startup_probe_params = "recipe_startup_probe_params"
    recipe_key_startup_probe_failure_threshold = "failure_threshold"
    recipe_key_startup_probe_path = "endpoint_path"
    recipe_key_startup_probe_port = "port"
    recipe_key_startup_probe_scheme = "scheme"
    recipe_key_startup_probe_initial_delay_seconds = "initial_delay_seconds"
    recipe_key_startup_probe_period_seconds = "period_seconds"
    recipe_key_startup_probe_success_threshold = "success_threshold"
    recipe_key_startup_probe_timeout_seconds = "timeout_seconds"

    # Check if app is ready to serve traffic
    # Continually runs during lifetime, and after startup (if defined)
    # If probe fails, k8s removes pod from load balancers and stops traffic
    # Additionally, marks pod as Not Ready rather than killing it.
    recipe_key_recipe_readiness_probe_enabled = "recipe_readiness_probe_enabled"
    recipe_key_readiness_probe_params = "recipe_readiness_probe_params"
    recipe_key_readiness_probe_failure_threshold = "failure_threshold"
    recipe_key_readiness_probe_path = "endpoint_path"
    recipe_key_readiness_probe_port = "port"
    recipe_key_readiness_probe_scheme = "scheme"
    recipe_key_readiness_probe_initial_delay_seconds = "initial_delay_seconds"
    recipe_key_readiness_probe_period_seconds = "period_seconds"
    recipe_key_readiness_probe_success_threshold = "success_threshold"
    recipe_key_readiness_probe_timeout_seconds = "timeout_seconds"

    # Architecture Constants
    recipe_key_arch_arm64 = "arm64"
    recipe_key_arch_amd64 = "amd64"

    # These map to Kubernetes 'resources' stanza to deal with Taints

    manifest_key_resources_enabled = "resources_enabled"
    recipe_key_recipe_nvidia_gpu_count = "recipe_nvidia_gpu_count"
    recipe_key_recipe_amd_gpu_count = "recipe_amd_gpu_count"
    recipe_key_recipe_ephemeral_storage_size = "recipe_ephemeral_storage_size"
    recipe_key_recipe_container_memory_size = "recipe_container_memory_size"
    recipe_key_recipe_container_cpu_count = "recipe_container_cpu_count"
    recipe_key_recipe_shared_memory_volume_size_limit_in_mb = "recipe_shared_memory_volume_size_limit_in_mb"

    #  Manifest Keys

    manifest_key_container_image = "container_image"
    manifest_key_container_command = "container_command"
    manifest_key_container_args = "container_args"
    manifest_key_init_container_mount_location = "pod_utility_mount_location"

    #  Addons

    # recipe_key_addons = "addons"
    # recipe_key_addons_db23ai = "db23ai"
    # recipe_key_addons_db23ai_free_sidb_enabled = "sidb_free_mode_enabled"
    # recipe_key_addons_db23ai_generate_credentials = "generate_credentials"
    # recipe_key_addons_db23ai_system_password = "system_password"
    # recipe_key_addons_db23ai_username = "username"
    # recipe_key_addons_db23ai_password = "password"
    # recipe_key_addons_db23ai_storage_size_in_gbs = "storage_size_in_gbs"

    # Lengths

    canonical_name_max_length = 32
    pool_name_max_length = 32

    # Dedicated Node Pools

    # recipes currently support dedicated node pools and shared node pools.  These l-values
    # are used as a label to enforce correct k8s pod->node scheduling.

    k8s_identity_label_deployment = "corrino"
    k8s_identity_label_deployment_slash = "corrino/"
    k8s_selector_label_pool_shared = "k8s_selector_label_pool_shared"
    k8s_selector_label_pool_shared_lvalue = "corrino/pool-shared"
    k8s_selector_label_pool_shared_any = "k8s_selector_label_pool_shared_any"
    k8s_selector_label_pool_shared_any_lvalue = "corrino/pool-shared-any"
    k8s_selector_label_pool_shared_rdma = "corrino/rdma"
    k8s_selector_label_pool_shared_any_rvalue = "true"
    # k8s_selector_label_pool_shared_any_lvalue = "corrino/pool-shared-any"
    # k8s_selector_label_pool_shared_any_rvalue = "true"
    k8s_selector_label_pool_dedicated = "k8s_selector_label_pool_dedicated"
    k8s_selector_label_pool_dedicated_lvalue = "corrino/pool-dedicated"

    # k8s_selector_label_dedicated_pool_flag = "k8s_selector_label_dedicated_pool_flag"
    # k8s_selector_label_dedicated_pool_value = "k8s_selector_label_dedicated_pool_value"
    # k8s_selector_label_shared_pool_flag = "k8s_selector_label_shared_pool_flag"
    # k8s_selector_label_shared_pool_value = "k8s_selector_label_shared_pool_value"

    pod_utility_image_name_arm64 = "pod-util-arm64"
    pod_utility_image_name_amd64 = "pod-util-amd64"
    if settings.LOCAL_MODE:
        pod_utility_image_name_arm64 = f"{pod_utility_image_name_arm64}-latest"
        pod_utility_image_name_amd64 = f"{pod_utility_image_name_amd64}-latest"

    # ARM64 architecture

    arch_arm64_supported_shape_names = ["VM.Standard.A1.Flex", "VM.Standard.A2.Flex", "VM.Standard.Ampere.Generic"]

    # Resource fields in a fixed, predictable order for consistent template rendering
    # CPU, Memory, GPU - ordered by resource priority
    team_resource_fields = [
        # CPU fields
        "cpu_nominal_quota",
        "cpu_borrowing_limit",
        "cpu_lending_limit",
        # Memory fields
        "mem_nominal_quota",
        "mem_borrowing_limit",
        "mem_lending_limit",
        # GPU fields
        "gpu_nominal_quota",
        "gpu_borrowing_limit",
        "gpu_lending_limit",
    ]

    # Ordered list of covered resource types to ensure consistent template rendering
    team_covered_resource_types = ["cpu", "memory", "nvidia.com/gpu"]

    def __init__(self, iterable=(), **kwargs):
        super().__init__(iterable, **kwargs)
        self.context = self.get_data("context", default="default")
        self.dry_run = self.get_bool_data("dry_run", default=False)

    def assert_version_support(self, version):
        if self.kind != version:
            raise CommandVersionNotSupportedError(f"command version not supported {version} / {self.kind}")

    def accept_contract_recipe(self, contract_dict):
        if self.recipe_key_deployment_group in contract_dict:
            return self._handle_deployment_group(contract_dict)
        else:
            self.set_recipe(contract_dict)
            self.set_canonical_name(contract_dict.get(Digest.recipe_key_deployment_name))
            self.add_internal_template_properties()
            return [self]

    def _resolve_dependencies(self, sub_deployment_map):
        """
        Performs a topological sort on the sub_deployments based on 'depends_on'.
        """
        graph = {name: set(data.get(self.recipe_key_depends_on, [])) for name, data in sub_deployment_map.items()}
        try:
            ts = TopologicalSorter(graph)
            return list(ts.static_order())
        except ValueError as e:
            # This catches cycles and missing dependencies
            raise RecipeError(
                f"Failed to resolve dependencies, check for cycles or missing sub_deployments: {e}"
            ) from e
        except Exception as e:
            raise RecipeError(
                f"Failed to resolve dependencies, check for cycles or missing sub_deployments: {e}"
            ) from e

    def _handle_deployment_group(self, contract_dict):
        """
        Processes a deployment group blueprint into a list of Digest objects with metadata.
        Import/export resolution is deferred to deployment time.
        """
        deployment_group = contract_dict.get(self.recipe_key_deployment_group, {})
        sub_deployments = deployment_group.get("deployments", [])
        if not sub_deployments:
            return []

        sub_deployment_map = {sd["name"]: sd for sd in sub_deployments}

        resolved_order = self._resolve_dependencies(sub_deployment_map)

        # Generate deployment group metadata
        deployment_group_name = deployment_group.get("name", "unnamed-group")
        deployment_group_id = self.get_canonical_form(deployment_group_name)

        sub_deployment_digests = []

        for sub_deployment_name in resolved_order:
            sub_deployment_data = sub_deployment_map[sub_deployment_name]
            sub_deployment_cmd = self.copy()

            # Process the sub_deployment's recipe without resolving imports yet
            sub_deployment_recipe = deepcopy(sub_deployment_data.get("recipe", {}))
            sub_deployment_cmd.set_recipe(sub_deployment_recipe)

            deployment_name = sub_deployment_recipe.get(Digest.recipe_key_deployment_name)
            if not deployment_name:
                raise RecipeError(
                    f"Sub_deployment '{sub_deployment_name}' is missing required key "
                    f"'{Digest.recipe_key_deployment_name}' in its recipe."
                )

            # Set deployment group metadata before setting canonical name
            sub_deployment_cmd.add_data("deployment_group_id", deployment_group_id)
            sub_deployment_cmd.add_data("deployment_group_name", deployment_group_name)

            sub_deployment_cmd.set_canonical_name(deployment_name)
            sub_deployment_cmd.add_internal_template_properties()

            # Store export metadata for deployment-time resolution
            sub_deployment_cmd.add_data("sub_deployment_name", sub_deployment_name)
            sub_deployment_cmd.add_data("sub_deployment_exports", sub_deployment_data.get(self.recipe_key_exports, []))
            sub_deployment_cmd.add_data(
                "sub_deployment_dependencies", sub_deployment_data.get(self.recipe_key_depends_on, [])
            )

            sub_deployment_digests.append(sub_deployment_cmd)

        return sub_deployment_digests

    def get_uuid(self) -> str:
        return self.get_data("uuid")

    def get_identifiers(self):
        return {
            "uuid": self.get_uuid(),
            "key": self.get_key(),
            self.recipe_key_canonical_name: self.get_canonical_name(),
        }

    def get_deployment_name(self):
        recipe = self.get_recipe()
        return recipe.get(self.recipe_key_deployment_name)

    def get_canonical_name(self) -> str:
        return self.get_data(self.recipe_key_canonical_name)

    def set_canonical_name(self, name):
        """
        Canonical name created to be compatible with Kubernetes object naming constraints.
        This routine does the following:
            Replace any punctuation with ''
            Strip leading and trailing whitespace
            Convert to lower case
            Replace spaces with dash
            Truncate if > max length

        For deployment groups, adds a unique suffix to prevent naming conflicts.
        """

        if name is None:
            raise RecipeError(f"{self.recipe_key_deployment_name} is required")

        modified_name = self.get_canonical_form(name)

        # For deployment groups, make the canonical name unique by adding deployment group context
        deployment_group_id = self.get_data("deployment_group_id")
        if deployment_group_id:
            # Take first 8 characters of the deployment group ID as a suffix
            group_suffix = deployment_group_id[:8]
            # Ensure the full name fits within the max length constraint
            max_base_length = self.canonical_name_max_length - len(group_suffix) - 1  # -1 for the dash
            if len(modified_name) > max_base_length:
                modified_name = modified_name[:max_base_length]
            modified_name = f"{modified_name}-{group_suffix}"

        self.add_data(self.recipe_key_canonical_name, modified_name[: self.canonical_name_max_length])

    @classmethod
    def get_canonical_form(cls, term):
        if term is None:
            return term

        # Replace all non-alphanumeric characters (excluding dashes) with a dash
        # Remove leading or trailing dashes (optional)
        # push to all lower case

        modified_name = re.sub(r"[^A-Za-z0-9\-]+", "-", term)
        modified_name = modified_name.strip("-")
        modified_name = modified_name.lower()
        return modified_name[: cls.canonical_name_max_length]

    def is_dry_run(self):
        return self.dry_run

    def set_recipe(self, contract_recipe):
        return self.add_data(self.recipe_key, contract_recipe)

    def get_recipe(self):
        return self.get_data(self.recipe_key)

    def get_recipe_id(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_id)

    def get_recipe_mode(self):
        recipe = self.get_recipe()
        mode = recipe.get(Digest.recipe_key_recipe_mode)

        if mode not in self.recipe_valid_modes:
            raise RecipeError(f"recipe mode is not recognized / {mode}")
        return mode

    def get_recipe_compartment_id(self):
        compartment_ocid = self.get_recipe().get(Digest.recipe_key_recipe_compartment_ocid)
        if compartment_ocid is None:
            compartment_ocid = settings.COMPARTMENT_ID
        return compartment_ocid

    def get_recipe_shape(self):
        """
        Returns the node shape for the recipe.
        If in shared pool mode, returns the shared node pool shape,
        otherwise returns the recipe node shape.
        """
        recipe = self.get_recipe()
        if self.is_shared_pool_mode():
            return recipe.get(self.recipe_key_shared_node_pool_shape)
        else:
            return recipe.get(self.recipe_key_recipe_node_shape)

    def get_recipe_ephemeral_storage(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_ephemeral_storage_size)

    def get_recipe_nvidia_gpu_count(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_nvidia_gpu_count)

    def get_recipe_boot_volume_size_in_gbs(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_node_boot_volume_size_in_gbs)

    def get_recipe_node_pool_size(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_node_pool_size)

    def get_recipe_shared_memory_volume_size(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_shared_memory_volume_size_limit_in_mb)

    def get_recipe_storage_group_id(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_storage_group_id)

    def get_recipe_node_architecture(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_node_selector_arch)

    def set_internals_architecture_to_arm64(self):
        self.get_internals()[self.recipe_key_recipe_node_selector_arch] = self.recipe_key_arch_arm64

    def get_recipe_flex_shape_ocpu_count(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_flex_shape_ocpu_count)

    def get_recipe_flex_shape_memory_size_in_gbs(self):
        recipe = self.get_recipe()
        return recipe.get(Digest.recipe_key_recipe_flex_shape_memory_size_in_gbs)

    def get_recipe_container_env(self):
        return self.get_recipe().get(self.recipe_key_recipe_container_env)

    def get_recipe_container_args(self):
        return self.get_recipe().get(self.recipe_key_recipe_container_args)

    def get_recipe_worker_subnet_nsg_ocid(self):
        return self.get_recipe().get(self.recipe_key_recipe_worker_subnet_nsg_ocid)

    def get_recipe_pod_subnet_ocid(self):
        return self.get_recipe().get(self.recipe_key_recipe_pod_subnet_ocid)

    def get_recipe_pod_subnet_nsg_ocid(self):
        return self.get_recipe().get(self.recipe_key_recipe_pod_subnet_nsg_ocid)

    def get_recipe_availability_domain(self):
        return self.get_recipe().get(self.recipe_key_recipe_availability_domain)

    def get_recipe_ssh_key(self) -> str:
        return self.get_recipe().get(self.recipe_key_recipe_public_ssh_key)

    def get_clean_recipe_ssh_key(self):
        raw_key = self.get_recipe_ssh_key()
        if not raw_key:
            return None
        key = raw_key.replace("\n", "")
        return key

    # ----------------------------------------------
    #  arm64 architecture helper methods
    # ----------------------------------------------

    def is_arm64_shape(self):
        shape_name = self.get_recipe_shape()
        return shape_name in self.arch_arm64_supported_shape_names

    # ----------------------------------------------
    #  step helper methods
    # ----------------------------------------------

    def set_steps(self, steps):
        self.add_data(self.recipe_key_recipe_steps, steps)

    def get_steps(self):
        steps = self.get_data(self.recipe_key_recipe_steps)
        if steps is None:
            steps = []
            self.add_data(self.recipe_key_recipe_steps, steps)
        return steps

    def add_steps(self, steps_list):
        steps = self.get_steps()
        steps += steps_list
        return steps

    def cancel_active_or_pending_steps(self):
        steps = self.get_steps()
        for step in steps:
            if not self.is_step_done(step):
                self.set_step_canceled(step)

    @classmethod
    def get_step_name(cls, step):
        return step["name"]

    @classmethod
    def set_step_done(cls, step):
        step["state"] = "done"

    @classmethod
    def set_step_active(cls, step):
        step["state"] = "active"

    @classmethod
    def set_step_canceled(cls, step):
        step["state"] = "canceled"

    @classmethod
    def set_step_deployment_state_change(cls, step, state):
        step["deployment_state"] = state

    @classmethod
    def is_step_done(cls, step):
        return step["state"] == "done"

    @classmethod
    def is_step_active(cls, step):
        return step["state"] == "active"

    @classmethod
    def is_step_canceled(cls, step):
        return step["state"] == "canceled"

    @classmethod
    def is_step_pending(cls, step):
        return step["state"] == "-"

    # ----------------------------------------------
    #  directive helper methods
    # ----------------------------------------------

    def get_directive(self):
        return self.get_data(self.recipe_key_recipe_directive)

    def set_directive(self, directive):
        self.add_data(self.recipe_key_recipe_directive, directive)
        self.add_log(f"Directive / {directive} / accepted")

    def is_directive_commission(self):
        return self.get_directive() == Digest.recipe_key_recipe_commission

    def is_directive_decommission(self):
        return self.get_directive() == Digest.recipe_key_recipe_decommission

    # ----------------------------------------------
    #  mode helper methods
    # ----------------------------------------------

    def is_service_mode(self):
        return self.get_recipe_mode() == Digest.recipe_key_recipe_mode_service

    def is_job_mode(self):
        return self.get_recipe_mode() == Digest.recipe_key_recipe_mode_job

    def is_update_mode(self):
        return self.get_recipe_mode() == Digest.recipe_key_recipe_mode_update

    def is_shared_pool_mode(self):
        return self.get_recipe_mode() == Digest.recipe_key_recipe_mode_shared_pool

    def is_team_mode(self):
        try:
            return self.get_recipe_mode() == Digest.recipe_key_recipe_mode_team
        except Exception:
            # If recipe_mode is missing or invalid, it's definitely not team mode
            return False

    def is_deployment_group(self):
        """Check if this recipe contains a deployment group."""
        recipe = self.get_recipe()
        return self.recipe_key_deployment_group in recipe

    def is_team_info_present(self):
        return self.get_recipe().get(self.recipe_key_team_info_object_key) is not None

    def is_team_object_present(self):
        return self.get_recipe().get(self.recipe_key_team_object_key) is not None

    # ----------------------------------------------
    #  node helper methods
    # ----------------------------------------------

    def is_recipe_bypassing_node_pool_provisioning(self):
        """
        FIXME this will confuse people
        meant for debugging
        """
        return self.get_recipe().get(self.recipe_key_bypass_node_pool_provisioning)

    def is_recipe_nvaie_enabled(self):
        return self.get_recipe().get(self.recipe_key_shared_pool_enable_nvaie) is True

    def is_recipe_ingress_disabled(self):
        return self.get_recipe().get(self.recipe_key_recipe_disable_ingress, False) is True

    def is_using_instance_pool(self):
        return self.get_recipe().get(self.recipe_key_shared_pool_use_instance_pool) is True

    def get_max_pods_per_node(self):
        value = self.get_recipe().get(self.recipe_key_recipe_max_pods_per_node, None)
        return value

    def set_max_pods_per_node_default(self):
        """If MIG is enabled, this value needs to increase. Since this cannot be
        changed after a node is up, setting a sane default.
        """
        if not self.is_shared_pool_mode():
            return
        if not self.is_mig_config_enabled():
            return
        value = self.get_max_pods_per_node()
        if value is None:
            self.get_recipe()[self.recipe_key_recipe_max_pods_per_node] = MIG_MAX_PODS_PER_NODE

    def get_node_image_ocid(self):
        value = self.get_recipe().get(self.recipe_key_recipe_node_image_ocid, None)
        return value

    def is_recipe_boot_volume_expansion_requested(self):
        value = self.get_recipe().get(self.recipe_key_recipe_node_boot_volume_size_in_gbs)
        return value is not None

    def is_mig_config_enabled(self):
        config = self.get_recipe().get(self.recipe_key_shared_node_pool_mig_config)
        return config is not None

    def is_mig_enabled_using_shared_pool(self):
        resource = self.get_recipe().get(self.recipe_key_mig_resource_request)
        return resource is not None

    def get_mig_config(self):
        value = self.get_recipe().get(self.recipe_key_shared_node_pool_mig_config)
        return value

    def get_mig_resource_request(self):
        value = self.get_recipe().get(self.recipe_key_mig_resource_request)
        return value

    def get_recipe_node_name(self):
        value = self.get_recipe().get(self.recipe_key_recipe_node_name)
        return value

    def get_recipe_node_labels(self):
        value = self.get_recipe().get(self.recipe_key_recipe_node_labels)
        return value

    def get_internal_node_labels(self):
        value = self.get_internals().get(self.recipe_key_recipe_node_labels)
        return value

    # ----------------------------------------------
    #  public service entrypoint helper methods
    # ----------------------------------------------

    def is_service_endpoint_enabled(self):
        return self.get_service_endpoint() is not None

    def is_rewrite_ingress_enabled(self):
        return self.get_internals().get("rewrite_ingress_enabled", False) is True

    def is_inference_gateway_endpoint_enabled(self):
        return settings.INFERENCE_GATEWAY_BASE is not None

    def is_prometheus_enabled(self):
        return self.get_recipe().get(self.recipe_key_recipe_prometheus_enabled) is True

    def is_service_entrypoint_type_load_balancer(self):
        """
        The json schema supports only one way of declaring dedicated load balancer based public IP.
        That property is a boolean in the 'endpoint_object'.
        """

        if self.is_service_endpoint_enabled():
            return False

        endpoint_object = self.get_service_endpoint_object()
        if endpoint_object:
            return endpoint_object.get(self.recipe_key_service_endpoint_object_prop_use_lb)
        else:
            return False

    def get_service_endpoint(self):
        service_endpoint = self.get_data(self.data_key_assigned_service_endpoint)
        if service_endpoint is None:
            service_endpoint = self.determine_service_endpoint()
            self.add_data(self.data_key_assigned_service_endpoint, service_endpoint)

        return service_endpoint

    def get_recipe_subdomain(self):
        return self.get_recipe().get(self.recipe_key_service_endpoint_subdomain)

    def determine_service_endpoint(self):
        """
        The json schema supports two ways of declaring an ingress domain.
        One is via an 'endpoint_object' with a few properties, the other is as a simple property.
        Additionally, we have the default behavior of using PUBLIC_ENDPOINT_BASE prefixed
        with canonical name for standard service entrypoint behavior.
        """

        endpoint_object = self.get_service_endpoint_object()
        if endpoint_object:
            ep = endpoint_object.get(self.recipe_key_service_endpoint_object_prop_domain)
            if ep is not None:
                logger.debug(f"{self.get_canonical_name()} / declared endpoint / {ep}")
                return ep

        ep = self.get_recipe().get(self.recipe_key_service_endpoint_domain)
        if ep is not None:
            logger.debug(f"{self.get_canonical_name()} / declared endpoint / {ep}")
            return ep

        # inference gateway
        if self.is_using_inference_gateway():
            return settings.INFERENCE_GATEWAY_BASE

        # classic way
        endpoint_base = settings.PUBLIC_ENDPOINT_BASE
        if endpoint_base is not None:
            domain = endpoint_base.removeprefix("*")
            domain = domain.removeprefix(".")
            if self.get_recipe_subdomain():
                subdomain = self.get_recipe_subdomain()
            else:
                subdomain = self.get_canonical_name().removesuffix(".")
            ep = f"{subdomain}.{domain}"
            logger.debug(f"{self.get_canonical_name()} / standard endpoint / {ep}")
            return ep

        return None

    def get_service_endpoint_object(self):
        return self.get_recipe().get(self.recipe_key_service_endpoint_object)

    # ----------------------------------------------
    #  addon helper methods
    # ----------------------------------------------

    # def is_addons_enabled(self):
    #     return self.get_addons_declaration() is not None
    #
    # def get_addons_declaration(self):
    #
    #     recipe = self.get_recipe()
    #     return recipe.get(self.recipe_key_addons)

    # ----------------------------------------------
    #  Oracle 23ai Database addon helper methods
    # ----------------------------------------------

    # def get_addons_db23ai_declaration (self):
    #
    #     decl = self.get_addons_declaration()
    #     return decl.get(self.recipe_key_addons_db23ai)
    #
    # def is_addons_db23ai_enabled(self):
    #
    #     decl = self.get_addons_db23ai_declaration()
    #     if decl is None:
    #         return False
    #
    #     return decl.get(self.recipe_key_addons_db23ai_free_sidb_enabled)

    # ----------------------------------------------
    # Archive Helpers
    # ----------------------------------------------

    def get_archived_properties(self) -> list:
        archive = self.get_data("archive")

        if archive is None:
            archive = []
            self.add_data("archive", archive)

        return archive

    def archive_property(self, property_key):
        property_value = self.get_data(property_key)
        if property_value is not None:
            archive = self.get_archived_properties()
            archive.append({"ts": self.get_now_timestamp(), property_key: property_value})
            self.del_data(property_key)

    # ----------------------------------------------
    # Internal template helpers
    # ----------------------------------------------

    def set_internals(self, dictionary):
        return self.add_data("internals", dictionary)

    def get_internals(self):
        return self.get_data("internals")

    def recipe_needs_image_uri(self):
        """The following recipes don't need an image. If none of these
        are set, the recipe needs an image URI.
        """
        return not any(
            [
                self.is_shared_pool_mode(),
                self.is_update_mode(),
                self.is_team_mode(),
            ]
        )

    def add_internal_template_properties(self):
        internals = dict()
        self.set_internals(internals)
        recipe = self.get_recipe()

        canonical_name = self.get_canonical_name()
        internals[self.recipe_key_canonical_name] = canonical_name
        internals["recipe_service_name"] = f"recipe-{canonical_name}"
        internals["recipe_job_name"] = f"recipe-{canonical_name}"
        internals["cleanup_job_name"] = f"recipe-{canonical_name}-cleanup"

        # set up the ocir registry and utility images URIs

        internals["image_pull_secrets_name"] = settings.IMAGE_PULL_SECRETS_NAME
        internals["image_registry_base_uri"] = settings.IMAGE_REGISTRY_BASE_URI

        # -------------------------------------------------------
        # handle shared vs dedicated node pools
        # -------------------------------------------------------

        # ensure that this recipe will only be scheduled on nodes(s) in the node pool it created.
        # internals['node_selector_pool_key'] = self.k8s_selector_label_dedicated_pool
        # internals['node_selector_canonical_name'] = canonical_name

        if self.is_shared_pool_mode():
            selector = self.get_shared_node_pool_selector()
            shape = self.get_recipe_shape()

            if selector:
                self.add_log(
                    f"Eligibility / shared node pool will accommodate recipes targeting {shape} "
                    f"with selector {selector}"
                )
            else:
                self.add_log(
                    f"Eligibility / shared node pool will accommodate recipes targeting {shape} and no selector"
                )

        else:
            if self.is_recipe_using_shared_node_pool():
                selector = self.get_recipe_using_shared_node_pool_selector()
                shape = self.get_recipe_shape()

                if selector:
                    internals[self.k8s_selector_label_pool_shared] = selector
                    self.add_log(
                        f"Affinity / recipe is eligible to deploy on {shape} shared pools with selector {selector}"
                    )
                else:
                    internals[self.k8s_selector_label_pool_shared_any] = self.k8s_selector_label_pool_shared_any_rvalue
                    self.add_log(f"Affinity / recipe is eligible to deploy on {shape} shared pools without a selector")
            else:
                shape = self.get_recipe_shape()
                internals[self.k8s_selector_label_pool_dedicated] = self.get_canonical_name()
                self.add_log(f"Node Pool / recipe is managing its own {shape} dedicated pool")

        # -------------------------------------------------------
        # add in helper internal properties that
        # simplify the template conditionals
        # -------------------------------------------------------

        volume_number = 1

        for key, value in recipe.items():
            if key == self.recipe_key_recipe_container_command_use_shell:
                internals[self.recipe_key_recipe_container_command] = ["/bin/sh", "-c"]

            elif key == self.recipe_key_recipe_flex_shape_memory_size_in_gbs:
                internals["shape_memory_size"] = value
                internals["shape_memory_size_with_units"] = f"{value}Gi"

            elif key in (self.recipe_key_recipe_node_labels, self.recipe_key_shared_node_pool_mig_config):
                node_labels = internals.get(self.recipe_key_recipe_node_labels, {})

                if key == self.recipe_key_recipe_node_labels:
                    node_labels.update(value)
                elif key == self.recipe_key_shared_node_pool_mig_config:  # mig config
                    node_labels["nvidia.com/mig.config"] = value

                internals[self.recipe_key_recipe_node_labels] = node_labels

            elif key == self.recipe_key_inference_gateway:
                params = recipe.get(key, dict())
                internals[self.inference_gateway_enabled] = True
                self.build_inference_gateway_internals(internals, params)

            elif key == self.recipe_key_mig_resource_request:
                internals[self.recipe_key_internal_mig_resource] = f"nvidia.com/mig-{value}"

            elif key == self.recipe_key_node_autoscaling_params:
                internals[self.recipe_key_recipe_node_autoscaling_enabled] = True
                params = recipe.get(key, dict())
                self.build_node_autoscaling_internals(internals, params)

            elif key == self.recipe_key_pod_autoscaling_params:
                internals[self.recipe_key_recipe_pod_autoscaling_enabled] = True
                params = recipe.get(key, dict())
                self.build_pod_autoscaling_internals(internals, params)

            elif key == self.recipe_key_liveness_probe_params:
                internals[self.recipe_key_recipe_liveness_probe_enabled] = True
                params = recipe.get(key, dict())
                self.build_liveness_startup_internals(internals, params, "liveness")

            elif key == self.recipe_key_startup_probe_params:
                internals[self.recipe_key_recipe_startup_probe_enabled] = True
                params = recipe.get(key, dict())
                self.build_liveness_startup_internals(internals, params, "startup")

            elif key == self.recipe_key_readiness_probe_params:
                internals[self.recipe_key_recipe_readiness_probe_enabled] = True
                params = recipe.get(key, dict())
                self.build_liveness_startup_internals(internals, params, "readiness")

            elif key in [self.recipe_key_file_storage]:
                file_systems = []
                internals["file_systems"] = file_systems
                internals[self.recipe_key_filesystems_enabled] = True
                for fs in value:
                    file_system = self.build_file_system_desc(fs, volume_number)
                    file_systems.append(file_system)
                    volume_number += 1

            elif key in [self.recipe_key_recipe_local_filesystem]:
                node_path_volumes = []
                internals["node_path_volumes"] = node_path_volumes
                for volume in value:
                    node_path_volume = self.build_node_path_volume_desc(volume, volume_number)
                    node_path_volumes.append(node_path_volume)
                    volume_number += 1

            elif key in [self.recipe_key_input_object_storage]:
                input_volumes = []
                internals["input_volumes"] = input_volumes
                internals[self.recipe_key_input_object_storage_enabled] = True

                for volume in value:
                    internal_volume = self.build_input_volume_desc(volume, volume_number)
                    input_volumes.append(internal_volume)
                    volume_number += 1

            elif key in [self.recipe_key_output_object_storage]:
                output_volumes = []
                internals["output_volumes"] = output_volumes
                internals[self.recipe_key_output_object_storage_enabled] = True

                for volume in value:
                    internal_volume = self.build_output_volume_desc(volume, volume_number)
                    output_volumes.append(internal_volume)
                    volume_number += 1

            elif key in [self.recipe_key_pvcs]:
                pvcs = []
                internals["pvcs"] = pvcs

                # set the storage group id for the PVCs (if not set, default to 1000)
                internals[self.recipe_key_recipe_storage_group_id] = value.get(
                    self.recipe_key_recipe_storage_group_id, 1000
                )

                # value is now an object with 'volumes' array
                volumes = value.get(self.recipe_key_pvcs_volumes, [])
                for pvc in volumes:
                    pvc_desc = self.build_pvc_desc(pvc)
                    pvcs.append(pvc_desc)

            elif key in [self.recipe_key_configmaps]:
                # Process ConfigMaps and indent data values for YAML literal blocks
                processed_configmaps = []
                for cm in value:
                    processed_cm = {
                        "name": cm.get("name"),
                        "mount_location": cm.get("mount_location"),
                        "default_mode": cm.get("default_mode"),
                        "data": {},
                    }
                    # Indent each line of data values by 4 spaces for YAML literal block
                    for data_key, data_value in cm.get("data", {}).items():
                        if data_value:
                            indented_lines = []
                            for line in data_value.split("\n"):
                                indented_lines.append("    " + line)
                            processed_cm["data"][data_key] = "\n".join(indented_lines)
                        else:
                            processed_cm["data"][data_key] = "    "
                    processed_configmaps.append(processed_cm)
                internals["configmaps"] = processed_configmaps

            elif key == self.recipe_key_recipe_additional_ingress_ports:
                # This is for the recipe_service_template.yaml
                # ports + names need to be unique
                processed_ingress_ports = []
                rewrite_ingress_ports = []
                rewrite_target = None
                seen_ports = set()  # Track unique ports for Service deduplication
                logger.debug(f"Ingress ports: {value}")
                for ingress_port in value:
                    port_num = ingress_port.get("port")
                    port_name = ingress_port.get("port_name", internals.get("recipe_service_name", ""))
                    current_rewrite_target = ingress_port.get(self.recipe_key_ingress_port_rewrite_target)
                    if current_rewrite_target:
                        rewrite_ingress_ports.append(ingress_port)
                        if rewrite_target is None:
                            rewrite_target = current_rewrite_target

                    # Service template will only create ports when port_name is set
                    if port_num in seen_ports:
                        continue
                    seen_ports.add(port_num)

                    # Service template breaks when port_name + port is not unique.
                    processed_port = {
                        "port": port_num,
                        "port_name": port_name,  # Only set for first occurrence of each port
                    }
                    processed_ingress_ports.append(processed_port)

                internals["service_ports"] = processed_ingress_ports
                if rewrite_ingress_ports:
                    internals["rewrite_ingress_ports"] = rewrite_ingress_ports
                    internals["rewrite_ingress_enabled"] = True
                    internals["rewrite_ingress_rewrite_target"] = rewrite_target
                logger.debug(f"Processed ingress ports: {processed_ingress_ports}")
                logger.debug(f"Unique ports seen: {seen_ports}")

            elif key in [self.recipe_key_team_object_key]:
                # if this is set, we are creating a team (Kueue)
                self.build_team_desc(value, internals)
            elif key == self.recipe_key_team_info_object_key:
                # if this is set, we are using teams (aka Kueue)
                self.build_team_info_desc(value, internals)
            elif (
                key == self.recipe_key_recipe_nvidia_gpu_count
                or key == self.recipe_key_shared_node_pool_mig_config
                or key == self.recipe_key_recipe_amd_gpu_count
            ):
                internals[self.manifest_key_resources_enabled] = True

            elif (
                key == self.recipe_key_recipe_ephemeral_storage_size
                or key == self.recipe_key_recipe_container_memory_size
            ):
                internals[self.manifest_key_resources_enabled] = True
                internals[f"{key}_with_units"] = f"{value}Gi"

            elif key == self.recipe_key_recipe_container_cpu_count:
                internals[self.manifest_key_resources_enabled] = True
                internals[self.recipe_key_recipe_container_cpu_count] = value

            elif key == self.recipe_key_recipe_shared_memory_volume_size_limit_in_mb:
                internals["shared_memory_volume_enabled"] = True
                internals[f"{key}_with_units"] = f"{value}Mi"

        # if use_team is true and resources are not enabled, raise an error
        if internals.get(self.manifest_key_use_team, None) and not internals.get(
            self.manifest_key_resources_enabled, None
        ):
            # Kueue requires resource requests when submitting a job in order to schedule a workload for it
            raise RecipeError("Must specify resource requests when submitting a recipe to a team")

        if self.is_recipe_multinode():
            internals["is_multinode"] = True

        if self.is_rdma_enabled():
            self.add_rdma_env_to_recipe_env(internals=internals)
            logger.debug(f"RDMA ENV: {internals['recipe_rdma_environment']}")

        if self.recipe_needs_image_uri():
            recipe_image_uri = recipe.get(self.recipe_key_recipe_container_image_uri)
            if recipe_image_uri is None:
                raise RecipeError("recipes require a recipe image URI")

        if not self.is_shared_pool_mode() and not self.is_team_mode():
            if self.is_service_endpoint_enabled():
                internals["service_endpoint_domain"] = self.get_service_endpoint()
            elif self.is_service_entrypoint_type_load_balancer():
                internals["service_endpoint_type_load_balancer"] = True

        # Set default for ingress proxy body size if not specified
        internals[self.recipe_key_recipe_ingress_proxy_body_size] = recipe.get(
            self.recipe_key_recipe_ingress_proxy_body_size, "2000m"
        )

    def build_team_desc(self, value, internals):
        """
        Process team object data and build team description with properties.
        """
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
        """
        Process team info object data and build team info description with properties.
        """
        team_name = value.get(self.recipe_key_team_info_object_team_name, "undefined_team_name")
        namespace_name = f"{team_name}-namespace"
        local_queue_name = f"{team_name}-local-queue"

        internals[self.manifest_key_use_team] = True
        internals[self.recipe_key_team_info_object_team_name] = team_name
        internals[self.manifest_key_team_local_queue_name] = local_queue_name
        internals[self.manifest_key_team_namespace_name] = namespace_name

    # -------------------------------------------------------
    # Input and Output Volume Helpers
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
        """
        Build PVC descriptor for persistent volume claims.
        """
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
    # Team Helpers
    # -------------------------------------------------------

    def get_team_name(self):
        # Get team name from either team object or team info object
        team_object = self.get_recipe().get(self.recipe_key_team_object_key)
        team_info_object = self.get_recipe().get(self.recipe_key_team_info_object_key)

        default = "undefined-team-name"

        # Use team_object if available, otherwise use team_info_object
        if team_object:
            return team_object.get(self.recipe_key_team_object_team_name, default).lower()
        if team_info_object:
            return team_info_object.get(self.recipe_key_team_info_object_team_name, default).lower()

        return default

    def build_team_covered_resources_desc(self, quotas: list[dict], covered_resources: list[str]):
        """
        Build covered_resources in a fixed, predictable order that matches template rendering.
        This ensures the order in coveredResources matches the order in the resources section.

        Args:
            quotas: List of quota dictionaries from the team definition

        Returns:
            List of covered resource types in the correct order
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
    # MultiNode Inference Helpers
    # -------------------------------------------------------
    def add_rdma_env_to_recipe_env(self, internals: dict):
        """This error should never be hit, as there is a guard in validation to ensure
        RDMA for the shape is supported based on RDMA_SHAPES.
        """
        shape = self.get_recipe_shape()
        node_rdma_details = RDMA_SHAPES.get(shape)
        if node_rdma_details is None:
            raise RecipeError(f"{self.get_recipe_shape()} not supported for RDMA.")
        rdma_env = node_rdma_details.get_rdma_environment()
        internals["recipe_rdma_environment"] = rdma_env

    # -------------------------------------------------------
    # Inference Gateway Helpers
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

    def get_inference_gateway(self):
        return self.get_recipe().get(self.recipe_key_inference_gateway, {})

    def is_using_inference_gateway(self):
        return self.get_recipe().get(self.recipe_key_inference_gateway) is not None

    def is_inference_gateway_api_key_enabled(self):
        inference_gateway = self.get_inference_gateway()
        return inference_gateway.get(self.inference_gateway_api_key, None) is not None

    # -------------------------------------------------------
    # Autoscaling Helpers
    # -------------------------------------------------------
    def is_node_autoscaling_enabled(self):
        return self.get_internals().get(self.recipe_key_recipe_node_autoscaling_enabled, False) is True

    def is_pod_autoscaling_enabled(self):
        return self.get_internals().get(self.recipe_key_recipe_pod_autoscaling_enabled, False) is True

    def get_min_nodes(self):
        return self.get_internals().get(self.recipe_key_node_autoscaling_min_nodes)

    def get_max_nodes(self):
        return self.get_internals().get(self.recipe_key_node_autoscaling_max_nodes)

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
        logger.debug(f"{internals=}")

    def get_probe_variable(self, probe_type, key):
        var_name = f"recipe_key_{probe_type}_probe_{key}"
        if hasattr(self, var_name):
            return getattr(self, var_name)
        raise ValueError(f"Invalid variable name for probes: {var_name}")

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
        logger.debug(f"{defaults=}")
        logger.debug(f"{PROBE_DEFAULTS=}")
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

    @classmethod
    def get_pod_utility_mount_location(cls, mount_location, is_for_cli=False):
        """
        make sure mount locations have a leading '/'
        oci cli bulk-upload and bulk-download require encounters permission
        issues if this prefix is not present.
        """

        mount_location = mount_location.removeprefix("/")
        if is_for_cli:
            return f"/oracle/{mount_location}"
        else:
            return f"/{mount_location}"

    def get_pod_utility_image_uri(self):
        image_name = self.pod_utility_image_name_arm64 if self.is_arm64_shape() else self.pod_utility_image_name_amd64
        software_version = f"-{settings.CONTROL_PLANE_VERSION}" if settings.CONTROL_PLANE_VERSION else ""
        return f"{settings.IMAGE_REGISTRY_BASE_URI}:{image_name}{software_version}"

    # ------------------------------------------------
    # Data Context-Aware Helpers
    # ------------------------------------------------

    """
    The Cmd base class maintains a single data dictionary.  As a convenience, we provide a
    way to set a data context which just means that, for problem domain-specific helper methods,
    we can create and then use dictionary object within the cmd data dictionary as the place where gets and puts
    are directed.  This allows logic to read and write the same key/value pairs to different nested dictionaries.
    """

    def get_manifest_reference(self, context_key: str) -> str:
        return self.get_context_data(context_key=context_key, data_key="manifest_reference")

    def set_manifest_reference(self, context_key: str, name: str):
        return self.add_context_data(context_key=context_key, data_key="manifest_reference", value=name)

    def is_manifest_deployed(self, context_key: str) -> bool:
        return bool(self.get_context_data(context_key=context_key, data_key="manifest_deployed"))

    def set_manifest_deployed(self, context_key: str, is_deployed: bool):
        return self.add_context_data(context_key=context_key, data_key="manifest_deployed", value=is_deployed)

    def get_manifest_type(self, context_key: str) -> str:
        return self.get_context_data(context_key=context_key, data_key="manifest_type")

    def set_manifest_type(self, context_key: str, manifest_type):
        return self.add_context_data(context_key=context_key, data_key="manifest_type", value=manifest_type)

    def get_template_name(self, context_key: str):
        return self.get_context_data(context_key=context_key, data_key="template_name")

    def set_template_name(self, context_key: str, name):
        return self.add_context_data(context_key=context_key, data_key="template_name", value=name)

    def get_manifest_audit_filename(self, context_key: str):
        filename = f"generated.{self.get_canonical_name()}.{context_key}.yaml"
        return filename

    # ------------------------------------------------
    # Node Pool Helpers
    # ------------------------------------------------

    def get_node_pool_name(self):
        """
        OCIAI-281 / enforce max length
        """
        return self.get_canonical_name()[: self.pool_name_max_length]

    def get_recipe_node_pool_name(self):
        return self.get_recipe().get(self.recipe_key_recipe_node_pool_name)

    def is_recipe_using_dedicated_node_pool(self):
        return not self.is_recipe_using_shared_node_pool()

    def is_recipe_using_shared_node_pool(self):
        return self.get_recipe().get(self.recipe_key_use_shared_node_pool) is True

    def is_rdma_enabled(self):
        return self.get_recipe().get(self.recipe_multinode_rdma_enabled_in_pool) is True

    def get_recipe_multinode_num_nodes_requested_from_pool(self):
        node_count = self.get_recipe().get(self.recipe_multinode_num_nodes_to_use_from_shared_pool, 1)
        return node_count

    def is_recipe_multinode(self):
        return self.get_recipe_multinode_num_nodes_requested_from_pool() > 1

    def get_recipe_using_shared_node_pool_selector(self):
        selector = self.get_recipe().get(self.recipe_key_use_shared_node_pool_selector)
        return self.get_canonical_form(selector)

    def get_shared_node_pool_size(self):
        return self.get_recipe().get(self.recipe_key_shared_node_pool_size)

    def is_shared_node_pool_boot_volume_expansion_requested(self):
        value = self.get_recipe().get(self.recipe_key_shared_node_pool_boot_volume_size_in_gbs)
        return value is not None

    def get_shared_node_pool_boot_volume_size_in_gbs(self):
        return self.get_recipe().get(self.recipe_key_shared_node_pool_boot_volume_size_in_gbs)

    def get_shared_node_pool_selector(self):
        selector = self.get_recipe().get(self.recipe_key_shared_node_pool_selector)
        return self.get_canonical_form(selector)

    def get_shared_node_flex_shape_memory(self):
        return self.get_recipe().get(self.recipe_key_shared_node_pool_flex_shape_memory)

    def get_shared_node_flex_shape_ocpu_count(self):
        return self.get_recipe().get(self.recipe_key_shared_node_pool_flex_shape_ocpu_count)

    # ------------------------------------------------
    # Validation Helpers
    # ------------------------------------------------
    # if cmd.skip_capacity_validation() or cmd.skip_quota_validation():
    def is_recipe_skipping_capacity_validation(self):
        value = self.get_recipe().get(self.recipe_key_skip_capacity_validation)
        logger.debug(f"recipe_key_skip_capacity_validation: {value}")
        return value is True

    def is_recipe_skipping_quota_validation(self):
        return self.get_recipe().get(self.recipe_key_skip_quota_validation) is True

    def get_validation_data(self):
        data = self.get_data("validation")
        if data is None:
            data = {"errors": [], "warnings": []}
            self.add_data("validation", data)
        return data

    def get_validation_errors(self):
        data = self.get_validation_data()
        return data.get("errors")

    def is_validation_errors_detected(self):
        return len(self.get_validation_errors()) != 0

    def log_validation_error(self, transgression):
        self.get_validation_errors().append(transgression)

    def get_validation_warnings(self):
        data = self.get_validation_data()
        return data.get("warnings")

    def is_validation_warnings_detected(self):
        return len(self.get_validation_warnings()) != 0

    def log_validation_warning(self, transgression):
        self.get_validation_warnings().append(transgression)

    def get_tensor_parallel_size_from_args(self) -> int:
        recipe_args = self.get_recipe_container_args()
        logger.debug(f"{recipe_args=}")
        if recipe_args:
            for i, arg in enumerate(recipe_args):
                # valid arguments for tensor paralle in vllm.
                if arg in ("--tensor-parallel-size", "-tp") and i + 1 < len(recipe_args):
                    try:
                        value = int(recipe_args[i + 1])
                        return value
                    except ValueError:  # the case when '$(tensor_parallel_size)' is passed, for example.
                        return None
        return None

    def get_tensor_parallel_size_from_env(self) -> int:
        recipe_env = self.get_recipe_container_env()
        logger.debug(f"{recipe_env=}")
        if recipe_env:
            for item in recipe_env:
                # Accept both the schema field name (lowercase) and the upper-case
                # form most inference servers actually read at runtime.
                key = (item.get("key") or "").lower()
                if key == "tensor_parallel_size":
                    value = item.get("value")
                    try:
                        return int(value)
                    except ValueError:
                        return None
        return None

    # ------------------------------------------------
    # Object Storage Helpers
    # ------------------------------------------------

    def get_recipe_input_object_storage_list(self) -> list:
        response = self.get_recipe().get(self.recipe_key_input_object_storage)
        if response is None:
            response = list()
        return response

    def get_recipe_output_object_storage_list(self) -> list:
        response = self.get_recipe().get(self.recipe_key_output_object_storage)
        if response is None:
            response = list()
        return response

    def get_recipe_file_system_list(self) -> list:
        response = self.get_recipe().get(self.recipe_key_file_storage)
        if response is None:
            response = list()
        return response

    def get_recipe_pvcs_object(self) -> dict:
        """
        Get the PVCs object from recipe (contains retain flag and volumes array).
        Returns empty dict if no PVCs declared.
        """
        response = self.get_recipe().get(self.recipe_key_pvcs)
        if response is None:
            response = {}
        return response

    def get_recipe_pvcs_list(self) -> list:
        """
        Get the list of PVC volumes from the pvcs object.
        Returns empty list if no PVCs declared.
        """
        pvcs_object = self.get_recipe_pvcs_object()
        volumes = pvcs_object.get(self.recipe_key_pvcs_volumes, [])
        return volumes

    def should_retain_pvcs_after_undeploy(self) -> bool:
        """
        Check if PVCs should be retained after undeploy.
        Returns False if no PVCs declared or retain flag not set.
        """
        pvcs_object = self.get_recipe_pvcs_object()
        return pvcs_object.get(self.recipe_key_pvcs_retain_after_undeploy, False)

    def get_recipe_configmaps_list(self) -> list:
        """
        Get the list of ConfigMaps from recipe.
        Returns empty list if no ConfigMaps declared.
        """
        configmaps = self.get_recipe().get(self.recipe_key_configmaps)
        if configmaps is None:
            return []
        return configmaps

    def get_recipe_volume_handle(self, object_storage_decl: dict):
        return object_storage_decl.get(self.recipe_key_volume_handle_name)

    def get_recipe_object_storage_par(self, object_storage_decl: dict):
        return object_storage_decl.get(self.recipe_key_object_storage_par)

    def get_recipe_file_system_ocid(self, object_storage_decl: dict):
        return object_storage_decl.get(self.recipe_key_file_system_ocid)

    def get_recipe_mount_target_ocid(self, object_storage_decl: dict):
        return object_storage_decl.get(self.recipe_key_mount_target_ocid)

    def get_recipe_object_storage_bucket_name(self, object_storage_decl: dict):
        return object_storage_decl.get(self.recipe_key_object_storage_bucket_name)

    def get_recipe_object_storage_mount_location(self, object_storage_decl: dict):
        return object_storage_decl.get(self.recipe_key_object_storage_mount_location)

    def get_recipe_object_storage_volume_size(self, object_storage_decl: dict):
        return object_storage_decl.get(self.recipe_key_object_storage_volume_size)

    def get_recipe_object_storage_internal_volume_name(self, object_storage_decl: dict):
        """
        Note: volume names are internal properties generated from the canonical name -- not part of the contract
        """
        return object_storage_decl.get(self.recipe_key_object_storage_volume_name)

    def get_recipe_object_storage_internal_volume_size_w_units(self, object_storage_decl: dict):
        """
        Note: volume wize with units is an internal property  -- not part of the contract
        """
        return object_storage_decl.get(self.recipe_key_object_storage_volume_size_w_units)

    def get_sub_deployment_name(self):
        """Get the sub_deployment name for deployment groups."""
        return self.get_data("sub_deployment_name")

    def get_sub_deployment_exports(self):
        """Get the export metadata for this sub_deployment."""
        return self.get_data("sub_deployment_exports", [])

    def get_sub_deployment_dependencies(self):
        return self.get_data("sub_deployment_dependencies", [])

    def is_deployment_group_sub_deployment(self):
        return self.get_data("deployment_group_id") is not None

    def get_deployment_group_name(self):
        """Get the original deployment group name (before hashing to create deployment_group_id)"""
        return self.get_data("deployment_group_name")

    def copy(self):
        """Create a copy of this Digest object."""
        new_digest = Digest(kind=self.kind)
        # Copy all the data from the current digest using deepcopy to handle nested structures
        for key, value in self.data.items():
            new_digest.add_data(key, deepcopy(value))
        return new_digest

    def resolve_recipe_placeholders(self, resolved_exports):
        """
        Resolve ${sub_deployment.export} placeholders in recipe fields.
        This is called during deployment time when exports are available.
        """
        recipe = self.get_recipe()
        self._resolve_placeholders_recursive(recipe, resolved_exports)

    def _resolve_placeholders_recursive(self, obj, resolved_exports, skip_keys=None):
        """
        Recursively resolve ${sub_deployment.export} placeholders in any string values.
        Skips specified keys (like recipe_configmaps) to avoid processing shell variables.
        """
        if skip_keys is None:
            skip_keys = {"recipe_configmaps"}

        if isinstance(obj, dict):
            for key, value in obj.items():
                if key not in skip_keys:
                    obj[key] = self._resolve_placeholders_recursive(value, resolved_exports, skip_keys)
        elif isinstance(obj, list):
            for i, item in enumerate(obj):
                obj[i] = self._resolve_placeholders_recursive(item, resolved_exports, skip_keys)
        elif isinstance(obj, str):
            return self._resolve_placeholder_value(obj, resolved_exports)

        return obj

    def _resolve_placeholder_value(self, value, resolved_exports):
        """
        Resolve ${sub_deployment.export} placeholders in a single value.
        """
        if not isinstance(value, str):
            return value

        # Pattern to match ${sub_deployment.export}
        pattern = r"\$\{([^}]+)\}"

        def replace_placeholder(match):
            placeholder = match.group(1)  # sub_deployment.export
            parts = placeholder.split(".", 1)
            if len(parts) != 2:
                logger.warning(f"Invalid placeholder format: ${{{placeholder}}}")
                return match.group(0)  # Return original if invalid

            sub_deployment_name, export_key = parts
            try:
                return resolved_exports[sub_deployment_name][export_key]
            except KeyError:
                logger.warning(f"Could not resolve placeholder: ${{{placeholder}}}")
                return match.group(0)  # Return original if not found

        return re.sub(pattern, replace_placeholder, value)
