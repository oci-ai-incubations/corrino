# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import hashlib
import logging
import os
import signal
import threading
import time

from django.conf import settings

from api.control_plane.digest import Digest
from api.control_plane.exporter import ExportCollector
from api.exceptions import (
    ControlPlaneEphemeralError,
    ControlPlaneError,
    LeaseBusyError,
    LeaseCollisionError,
    OCIConnectionTimeoutEphemeralError,
    RecipeError,
)
from api.handlers import (
    AddonDecommissionHandler,
    AddonHandler,
    ClusterNetworkCommissionHandler,
    ClusterNetworkDecommissionHandler,
    ClusterNetworkMonitoringHandler,
    ClusterQueueCommissionHandler,
    ClusterQueueDecommissionHandler,
    CohortCommissionHandler,
    CohortDecommissionHandler,
    DataCollectionCommissionHandler,
    DataCollectionDecommissionHandler,
    InstancePoolCommissionHandler,
    InstancePoolDecommissionHandler,
    InstancePoolMonitoringHandler,
    KongConsumerCommissionHandler,
    KongConsumerDecommissionHandler,
    KongIngressCommissionHandler,
    KongIngressDecommissionHandler,
    KongPluginKeyAuthCommissionHandler,
    KongPluginKeyAuthDecommissionHandler,
    LoadBalancingDecommissionHandler,
    LoadBalancingHandler,
    LocalQueueCommissionHandler,
    LocalQueueDecommissionHandler,
    MigConfigCommissionHandler,
    NamespaceCommissionHandler,
    NamespaceDecommissionHandler,
    NodePoolAutoScalingCommissionHandler,
    NodePoolAutoScalingDecommissionHandler,
    NodePoolDecommissionHandler,
    NodePoolHandler,
    NodePoolLabelerCommissionHandler,
    PodAutoScalingCommissionHandler,
    PodAutoScalingDecommissionHandler,
    PriorityClassCommissionHandler,
    PriorityClassDecommissionHandler,
    PrometheusCommissionHandler,
    PrometheusDecommissionHandler,
    PublicAccessCommissionHandler,
    PublicAccessDecommissionHandler,
    RecipeConfigMapCommissionHandler,
    RecipeConfigMapDecommissionHandler,
    RecipeDeploymentCommissionHandler,
    RecipeDeploymentDecommissionHandler,
    RecipeDeploymentDeployingHandler,
    RecipeDeploymentMonitoringHandler,
    RecipeJobDecommissionHandler,
    RecipeJobDeployHandler,
    RecipeJobMonitoringHandler,
    RecipeLWSCommissionHandler,
    RecipeLWSDecommissionHandler,
    RecipePVCCommissionHandler,
    RecipePVCDecommissionHandler,
    RecipeServiceCommissionHandler,
    RecipeServiceDecommissionHandler,
    RecipeStorageCommissionHandler,
    RecipeStorageDecommissionHandler,
    ResourceFlavorCommissionHandler,
    ResourceFlavorDecommissionHandler,
    RewriteIngressCommissionHandler,
    RewriteIngressDecommissionHandler,
    SecretsCommissionHandler,
    SecretsDecommissionHandler,
    SharedNodePoolDecommissionHandler,
    SharedNodePoolHandler,
    SharedNodePoolMonitoringHandler,
    StorageCollectionJobDecommissionHandler,
    StorageCollectionJobHandler,
    StorageCollectionMonitoringHandler,
    TeamMonitoringHandler,
    UpdateDecommissionHandler,
)
from api.models.deployment import Deployment
from api.sdk.k8s_client import restart_k8s_client
from api.sdk.oci_client import restart_oci_client

logger = logging.getLogger("control")

# Name for kubernetes object should match kubernetes "Kind".
# Not all things in list are kubernetes "Kind".
handlers = {
    "deploy_node_resources": NodePoolHandler,
    "deploy_addons": AddonHandler,
    "deploy_recipe_deployment": RecipeDeploymentCommissionHandler,
    "deploy_recipe_job": RecipeJobDeployHandler,
    "deploy_storage_job": StorageCollectionJobHandler,
    "deploy_recipe_storage": RecipeStorageCommissionHandler,
    "deploy_recipe_pvc": RecipePVCCommissionHandler,
    "deploy_recipe_configmap": RecipeConfigMapCommissionHandler,
    "deploy_recipe_service": RecipeServiceCommissionHandler,
    "deploy_public_access": PublicAccessCommissionHandler,
    "deploy_rewrite_ingress": RewriteIngressCommissionHandler,
    "deploy_load_balancing": LoadBalancingHandler,
    "deploy_node_autoscaling": NodePoolAutoScalingCommissionHandler,
    "deploy_pod_autoscaling": PodAutoScalingCommissionHandler,
    "deploy_data_collection": DataCollectionCommissionHandler,
    "deploy_leader_worker_set": RecipeLWSCommissionHandler,
    "deploy_node_labeler": NodePoolLabelerCommissionHandler,
    "deploy_mig_config": MigConfigCommissionHandler,
    "deploy_local_queue": LocalQueueCommissionHandler,
    "deploy_cohort": CohortCommissionHandler,
    "deploy_namespace": NamespaceCommissionHandler,
    "deploy_priority_class": PriorityClassCommissionHandler,
    "deploy_cluster_queue": ClusterQueueCommissionHandler,
    "deploy_resource_flavors": ResourceFlavorCommissionHandler,
    "deploy_prometheus": PrometheusCommissionHandler,
    "deploy_kong_consumer": KongConsumerCommissionHandler,
    "deploy_secrets": SecretsCommissionHandler,
    "deploy_kong_plugin_key_auth": KongPluginKeyAuthCommissionHandler,
    "deploy_kong_ingress": KongIngressCommissionHandler,
    "monitor_recipe_deployment": RecipeDeploymentMonitoringHandler,
    "monitor_deployment_pod_creation": RecipeDeploymentDeployingHandler,
    "monitor_recipe_service": RecipeDeploymentMonitoringHandler,
    "monitor_recipe_job": RecipeJobMonitoringHandler,
    "monitor_storage_job": StorageCollectionMonitoringHandler,
    "monitor_team": TeamMonitoringHandler,
    "decommission_public_access": PublicAccessDecommissionHandler,
    "decommission_rewrite_ingress": RewriteIngressDecommissionHandler,
    "decommission_recipe_deployment": RecipeDeploymentDecommissionHandler,
    "decommission_recipe_job": RecipeJobDecommissionHandler,
    "decommission_storage_job": StorageCollectionJobDecommissionHandler,
    "decommission_recipe_storage": RecipeStorageDecommissionHandler,
    "decommission_recipe_pvc": RecipePVCDecommissionHandler,
    "decommission_recipe_configmap": RecipeConfigMapDecommissionHandler,
    "decommission_recipe_service": RecipeServiceDecommissionHandler,
    "decommission_addons": AddonDecommissionHandler,
    "decommission_node_resources": NodePoolDecommissionHandler,
    "decommission_load_balancing": LoadBalancingDecommissionHandler,
    "deploy_shared_pool_resources": SharedNodePoolHandler,
    "deploy_cluster_network_resources": ClusterNetworkCommissionHandler,
    "deploy_instance_pool_resources": InstancePoolCommissionHandler,
    "monitor_shared_pool_resources": SharedNodePoolMonitoringHandler,
    "monitor_cluster_network_resources": ClusterNetworkMonitoringHandler,
    "monitor_instance_pool_resources": InstancePoolMonitoringHandler,
    "decommission_shared_pool_resources": SharedNodePoolDecommissionHandler,
    "decommission_instance_pool_resources": InstancePoolDecommissionHandler,
    "decommission_cluster_network_resources": ClusterNetworkDecommissionHandler,
    "decommission_node_autoscaling": NodePoolAutoScalingDecommissionHandler,
    "decommission_pod_autoscaling": PodAutoScalingDecommissionHandler,
    "decommission_prometheus": PrometheusDecommissionHandler,
    "decommission_data_collection": DataCollectionDecommissionHandler,
    "decommission_leader_worker_set": RecipeLWSDecommissionHandler,
    "decommission_update": UpdateDecommissionHandler,
    "decommission_cohort": CohortDecommissionHandler,
    "decommission_namespace": NamespaceDecommissionHandler,
    "decommission_cluster_queue": ClusterQueueDecommissionHandler,
    "decommission_local_queue": LocalQueueDecommissionHandler,
    "decommission_resource_flavors": ResourceFlavorDecommissionHandler,
    "decommission_priority_class": PriorityClassDecommissionHandler,
    "decommission_kong_consumer": KongConsumerDecommissionHandler,
    "decommission_secrets": SecretsDecommissionHandler,
    "decommission_kong_plugin_key_auth": KongPluginKeyAuthDecommissionHandler,
    "decommission_kong_ingress": KongIngressDecommissionHandler,
}

service_commission_steps = [
    {"name": "deploy_node_resources", "state": "-"},
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_node_autoscaling", "state": "-"},
    {"name": "deploy_addons", "state": "-"},
    {"name": "deploy_recipe_storage", "state": "-"},
    {"name": "deploy_recipe_pvc", "state": "-"},
    {"name": "deploy_recipe_configmap", "state": "-"},
    {"name": "deploy_recipe_deployment", "state": "-"},
    {"name": "monitor_deployment_pod_creation", "state": "-"},
    {"name": "deploy_recipe_service", "state": "-"},
    {"name": "deploy_leader_worker_set", "state": "-"},
    {"name": "deploy_prometheus", "state": "-"},
    {"name": "deploy_pod_autoscaling", "state": "-"},
    {"name": "deploy_public_access", "state": "-"},
    {"name": "deploy_rewrite_ingress", "state": "-"},
    {"name": "deploy_secrets", "state": "-"},
    {"name": "deploy_kong_consumer", "state": "-"},
    {"name": "deploy_kong_plugin_key_auth", "state": "-"},
    {"name": "deploy_kong_ingress", "state": "-"},
    {"name": "deploy_data_collection", "state": "-"},
    {"name": "monitor_recipe_deployment", "state": "-"},
]

service_decommission_steps = [
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_kong_ingress", "state": "-"},
    {"name": "decommission_kong_plugin_key_auth", "state": "-"},
    {"name": "decommission_kong_consumer", "state": "-"},
    {"name": "decommission_secrets", "state": "-"},
    {"name": "decommission_rewrite_ingress", "state": "-"},
    {"name": "decommission_public_access", "state": "-"},
    {"name": "decommission_leader_worker_set", "state": "-"},
    {"name": "decommission_recipe_service", "state": "-"},
    {"name": "decommission_recipe_deployment", "state": "-"},
    {"name": "decommission_recipe_configmap", "state": "-"},
    {"name": "decommission_recipe_pvc", "state": "-"},
    {"name": "decommission_addons", "state": "-"},
    {"name": "decommission_pod_autoscaling", "state": "-"},
    {"name": "decommission_prometheus", "state": "-"},
    {"name": "decommission_node_autoscaling", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

job_commission_steps = [
    {"name": "deploy_node_resources", "state": "-"},
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_addons", "state": "-"},
    {"name": "deploy_recipe_storage", "state": "-"},
    {"name": "deploy_recipe_pvc", "state": "-"},
    {"name": "deploy_recipe_configmap", "state": "-"},
    {"name": "deploy_prometheus", "state": "-"},
    {"name": "deploy_recipe_job", "state": "-"},
    {"name": "monitor_recipe_job", "state": "-"},
    {"name": "deploy_storage_job", "state": "-"},
    {"name": "deploy_data_collection", "state": "-"},
    {"name": "monitor_storage_job", "state": "-"},
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_recipe_job", "state": "-"},
    {"name": "decommission_storage_job", "state": "-"},
    {"name": "decommission_recipe_configmap", "state": "-"},
    {"name": "decommission_recipe_pvc", "state": "-"},
    {"name": "decommission_recipe_storage", "state": "-"},
    {"name": "decommission_prometheus", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

job_decommission_steps = [
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_recipe_job", "state": "-"},
    {"name": "decommission_storage_job", "state": "-"},
    {"name": "decommission_recipe_configmap", "state": "-"},
    {"name": "decommission_recipe_pvc", "state": "-"},
    {"name": "decommission_recipe_storage", "state": "-"},
    {"name": "decommission_prometheus", "state": "-"},
    {"name": "decommission_addons", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

# More can be added here as things are required / wanted.
update_commission_steps = [
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_mig_config", "state": "-"},
    {"name": "decommission_update", "state": "-"},
]

shared_pool_commission_steps = [
    {"name": "deploy_shared_pool_resources", "state": "-"},
    {"name": "deploy_cluster_network_resources", "state": "-"},
    {"name": "deploy_instance_pool_resources", "state": "-"},
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_mig_config", "state": "-"},
    {"name": "deploy_node_autoscaling", "state": "-"},
    {"name": "deploy_data_collection", "state": "-"},
    {"name": "monitor_shared_pool_resources", "state": "-"},
    {"name": "monitor_instance_pool_resources", "state": "-"},
    {"name": "monitor_cluster_network_resources", "state": "-"},
]

shared_pool_decommission_steps = [
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_node_autoscaling", "state": "-"},
    {"name": "decommission_cluster_network_resources", "state": "-"},
    {"name": "decommission_shared_pool_resources", "state": "-"},
    {"name": "decommission_instance_pool_resources", "state": "-"},
    {"name": "decommission_cluster_network_resources", "state": "-"},
]

team_commission_steps = [
    {"name": "deploy_namespace", "state": "-"},
    {"name": "deploy_cohort", "state": "-"},
    {"name": "deploy_resource_flavors", "state": "-"},
    {"name": "deploy_cluster_queue", "state": "-"},
    {"name": "deploy_local_queue", "state": "-"},
    {"name": "deploy_priority_class", "state": "-"},
    {"name": "monitor_team", "state": "-"},
]

team_decommission_steps = [
    {"name": "decommission_local_queue", "state": "-"},
    {"name": "decommission_cluster_queue", "state": "-"},
    {"name": "decommission_resource_flavors", "state": "-"},
    {"name": "decommission_priority_class", "state": "-"},
    {"name": "decommission_cohort", "state": "-"},
    {"name": "decommission_namespace", "state": "-"},
]


version = "corrino-1.0.1"

# Mode to steps mapping
mode_steps_map = {
    "job": {"commission": job_commission_steps, "decommission": job_decommission_steps},
    "service": {"commission": service_commission_steps, "decommission": service_decommission_steps},
    "update": {
        "commission": update_commission_steps,
        "decommission": [],  # No decommission steps for update mode
    },
    "shared_node_pool": {"commission": shared_pool_commission_steps, "decommission": shared_pool_decommission_steps},
    "team": {"commission": team_commission_steps, "decommission": team_decommission_steps},
}


class ControlPlaneManager:
    """
    This is the controller construct for the system.  It manages Digest state and delegates
    use-case specific, stepwise processing to Handler implementations.
    """

    @classmethod
    def create_deployment(cls, recipe):
        # Check if this is a deployment group recipe
        if Digest.recipe_key_deployment_group in recipe:
            return cls._create_deployment_group(recipe)
        else:
            return cls._create_single_deployment(recipe)

    @classmethod
    def _create_single_deployment(cls, recipe):
        """Create a single deployment (original behavior)"""
        uuid = cls.get_recipe_md5_hash(recipe[Digest.recipe_key_deployment_name])
        command = cls.create_new_command(directive="commission", recipe=recipe, uuid=uuid)
        return command

    @classmethod
    def _create_deployment_group(cls, recipe):
        """Create multiple deployments for a deployment group with dependency tracking"""
        logger.info("Creating deployment group with multiple sub-deployments")

        # Extract the deployment group name and create ID from it
        deployment_group = recipe.get(Digest.recipe_key_deployment_group, {})
        deployment_group_name = deployment_group.get("name", "unnamed-group")
        deployment_group_id = cls.get_recipe_md5_hash(deployment_group_name)

        # Create a temporary digest to parse the deployment group
        temp_digest = Digest(kind=version)
        sub_deployment_digests = temp_digest.accept_contract_recipe(recipe)

        created_deployments = []

        for index, sub_digest in enumerate(sub_deployment_digests):
            # Generate unique UUID for each sub-deployment
            deployment_name = sub_digest.get_deployment_name()
            uuid = cls.get_recipe_md5_hash(f"{deployment_group_id}_{deployment_name}")

            # Set up the command with all necessary data
            sub_digest.add_data("uuid", uuid)
            sub_digest.set_directive("commission")

            compartment_id = sub_digest.get_recipe_compartment_id()
            sub_digest.add_data("compartment_id", compartment_id)
            sub_digest.add_data("oke_cluster_id", settings.OKE_CLUSTER_ID)
            sub_digest.add_data("region_name", settings.REGION_NAME)

            # Add deployment group metadata
            sub_digest.add_data("deployment_group_id", deployment_group_id)
            sub_digest.add_data("deployment_group_name", deployment_group_name)
            sub_digest.add_data("deployment_group_index", index)
            sub_digest.add_data("deployment_group_total", len(sub_deployment_digests))

            # Make deployment_name unique by appending deployment_group_name to avoid conflicts
            original_deployment_name = sub_digest.get_deployment_name()
            unique_deployment_name = f"{original_deployment_name}-{deployment_group_name}"

            # Update the recipe with the unique deployment name
            recipe = sub_digest.get_recipe()
            recipe[Digest.recipe_key_deployment_name] = unique_deployment_name
            sub_digest.set_recipe(recipe)

            # Re-set canonical name now that deployment_group_id is available
            # This ensures unique resource names for deployment groups
            deployment_name = sub_digest.get_deployment_name()
            sub_digest.set_canonical_name(deployment_name)

            # Re-generate internal template properties with the updated canonical name
            sub_digest.add_internal_template_properties()

            sub_digest.add_log(f"Deployment Group / {deployment_name} / initializing")
            sub_digest.add_log(f"Canonical / name assignment / {sub_digest.get_canonical_name()}")

            # Get the recipe mode and set up steps
            mode = sub_digest.get_recipe_mode()
            directive = "commission"

            try:
                steps = mode_steps_map[mode][directive]
                sub_digest.set_steps(steps)
            except KeyError as err:
                raise RecipeError(f"unexpected recipe mode or missing steps for mode: {mode}") from err

            # Create deployment entry - only the first one starts as ACTIVE, others as SCHEDULED
            dependencies = sub_digest.get_sub_deployment_dependencies()
            initial_state = Deployment.States.ACTIVE if not dependencies else Deployment.States.SCHEDULED

            Deployment.create_entry(cmd=sub_digest, uuid=uuid, state=initial_state)
            created_deployments.append({"uuid": uuid, "command": sub_digest})

            if dependencies:
                sub_digest.add_log(f"Deployment Group / waiting for dependencies: {dependencies}")
            else:
                sub_digest.add_log("Deployment Group / starting immediately (no dependencies)")
                # For deployments with no dependencies, don't trigger activation here
                # They will trigger dependency checks when they reach MONITORING state

        logger.info(f"Created {len(created_deployments)} deployments in group {deployment_group_id}")
        return created_deployments

    @classmethod
    def _handle_deployment_group_activation(cls, activated_command):
        """Handle activation of a deployment in a deployment group"""
        deployment_group_id = activated_command.get_data("deployment_group_id")
        activated_sub_deployment_name = activated_command.get_sub_deployment_name()

        logger.info(f"Deployment group activation: {activated_sub_deployment_name} in group {deployment_group_id}")

        # Try to collect exports from the activated deployment
        # If export collection fails (i.e. deployment is ready but exports are empty), this will raise
        # ExportingVariableError
        exports = ExportCollector.collect_deployment_exports(activated_command)

        # Only proceed with dependency activation if we successfully collected exports
        # or if no exports were declared for this deployment
        declared_exports = activated_command.get_sub_deployment_exports()
        if not declared_exports or exports:
            # Find and activate dependent deployments
            cls._activate_dependent_deployments(deployment_group_id, activated_sub_deployment_name, exports)
        else:
            logger.info(
                f"Exports declared but not yet available for {activated_sub_deployment_name}. "
                f"Deferring dependency activation."
            )

    @classmethod
    def _activate_dependent_deployments(cls, deployment_group_id, activated_sub_deployment_name, exports):
        """Find and activate deployments that depend on the activated deployment"""
        # Find all scheduled deployments in the same group
        scheduled_deployments = Deployment.objects.filter(
            command__data__deployment_group_id=deployment_group_id, state=Deployment.States.SCHEDULED
        )

        for deployment in scheduled_deployments:
            deployment_cmd = deployment.get_cmd()
            dependencies = deployment_cmd.get_sub_deployment_dependencies()

            # Check if this deployment depends on the activated one
            if activated_sub_deployment_name in dependencies:
                logger.info(f"Resolving exports for dependent deployment: {deployment_cmd.get_sub_deployment_name()}")

                # Build resolved exports map for this deployment
                resolved_exports = cls._build_resolved_exports_for_deployment(deployment_group_id, deployment_cmd)
                resolved_exports[activated_sub_deployment_name] = exports

                # Resolve placeholders in the recipe
                deployment_cmd.resolve_recipe_placeholders(resolved_exports)

                # Check if all dependencies are satisfied
                if cls._are_all_dependencies_satisfied(deployment_cmd, resolved_exports):
                    logger.info(f"All dependencies satisfied, activating: {deployment_cmd.get_sub_deployment_name()}")
                    Deployment.update_cmd_active(deployment_cmd)
                else:
                    logger.info(f"Still waiting for more dependencies: {deployment_cmd.get_sub_deployment_name()}")
                    Deployment.update_entry(deployment_cmd)

    @classmethod
    def _build_resolved_exports_for_deployment(cls, deployment_group_id, deployment_cmd):
        """
        Build a dictionary of resolved exports for all deployments in the same deployment group.
        This includes both exports and recipe properties.
        """
        # Get all deployments in the same deployment group
        all_deployments = Deployment.get_all_current_entries()
        resolved_exports = {}

        for deployment in all_deployments:
            cmd = Digest(deployment.command)
            if cmd.get_data("deployment_group_id") == deployment_group_id:
                sub_name = cmd.get_sub_deployment_name()
                if sub_name:
                    # Try to collect exports (service_url, internal_dns_name, etc.)
                    # If export collection fails (i.e. deployment is ready but exports are empty), this will
                    # raise ExportingVariableError
                    exports = ExportCollector.collect_deployment_exports(cmd)

                    # Collect recipe properties for interpolation
                    recipe_properties = cls._collect_recipe_properties(cmd)

                    # Combine exports and recipe properties
                    resolved_exports[sub_name] = {**exports, **recipe_properties}

        return resolved_exports

    @classmethod
    def _collect_recipe_properties(cls, deployment_cmd):
        """
        Collect recipe properties that can be referenced by other deployments.
        Uses all recipe key constants defined in Digest class.
        """
        recipe = deployment_cmd.get_recipe()
        accessible_properties = {}

        # Get all recipe key constants from Digest class
        for attr_name in dir(Digest):
            if attr_name.startswith("recipe_key_"):
                recipe_key = getattr(Digest, attr_name)
                if isinstance(recipe_key, str):  # Ensure it's a string constant
                    value = recipe.get(recipe_key)
                    if value is not None:
                        accessible_properties[recipe_key] = value

        return accessible_properties

    @classmethod
    def _are_all_dependencies_satisfied(cls, deployment_cmd, resolved_exports):
        """Check if all dependencies for a deployment are satisfied by checking their states"""
        dependencies = deployment_cmd.get_sub_deployment_dependencies()
        if not dependencies:
            return True

        deployment_group_id = deployment_cmd.get_data("deployment_group_id")
        if not deployment_group_id:
            return True

        logger.debug(f"Checking dependencies for {deployment_cmd.get_sub_deployment_name()}: {dependencies}")

        # Get all deployments in the same deployment group
        all_deployments = Deployment.get_all_current_entries()
        group_deployments = {}

        for deployment in all_deployments:
            cmd = Digest(deployment.command)
            if cmd.get_data("deployment_group_id") == deployment_group_id:
                sub_name = cmd.get_sub_deployment_name()
                group_deployments[sub_name] = deployment

        # Check each dependency's state
        for dependency_name in dependencies:
            dependency_deployment = group_deployments.get(dependency_name)
            if not dependency_deployment:
                logger.warning(f"Dependency {dependency_name} not found in deployment group")
                return False

            # Use the centralized method to check if dependency is ready
            if not dependency_deployment.is_ready_for_dependents():
                logger.debug(f"Dependency {dependency_name} not ready yet (state: {dependency_deployment.state})")
                return False

            logger.debug(f"Dependency {dependency_name} is ready (state: {dependency_deployment.state})")

        logger.info(f"All dependencies satisfied for {deployment_cmd.get_sub_deployment_name()}")
        return True

    @classmethod
    def archive_deployment(cls, uuid):
        results = Deployment.objects.get(uuid=uuid)
        Deployment.update_cmd_archived(cmd=results.get_cmd())

    @classmethod
    def get_digest(cls, uuid) -> Digest:
        deployment = Deployment.objects.get(uuid=uuid)
        return Digest(deployment.command)

    @classmethod
    def commission_deployment(cls, uuid):
        results = Deployment.objects.get(uuid=uuid)
        command = cls.update_directive(command=results.get_cmd(), directive="commission")
        return command

    @classmethod
    def decommission_deployment(cls, uuid):
        results = Deployment.objects.get(uuid=uuid)
        command = cls.update_directive(command=results.get_cmd(), directive="decommission")
        return command

    @classmethod
    def create_new_command(cls, directive, recipe, uuid):
        # create a new command and initialize it with the public (aka contract)
        # form of the recipe.  this acceptable step adds several internal key/value
        # pairs to the recipe to facilitate downstream processing.

        # RecipeValidator(recipe).validate(throw_exception=True)

        command = Digest(kind=version)
        command.accept_contract_recipe(recipe)

        command.add_data("uuid", uuid)
        command.set_directive(directive)

        compartment_id = command.get_recipe_compartment_id()

        command.add_data("compartment_id", compartment_id)
        command.add_data("oke_cluster_id", settings.OKE_CLUSTER_ID)
        command.add_data("region_name", settings.REGION_NAME)

        command.add_log("Command / initializing")
        command.add_log(f"Canonical / name assignment / {command.get_canonical_name()}")

        # Get the recipe mode
        mode = command.get_recipe_mode()
        directive = "commission" if command.is_directive_commission() else "decommission"

        try:
            steps = mode_steps_map[mode][directive]
            command.set_steps(steps)
        except KeyError as err:
            raise RecipeError(f"unexpected recipe mode or missing steps for mode: {mode}") from err

        Deployment.create_entry(cmd=command, uuid=uuid)
        return command

    @classmethod
    def is_directive_commission(cls, directive):
        return directive == "commission"

    @classmethod
    def update_directive(cls, command: Digest, directive):
        try:
            ControlPlaneLeaseManager.acquire_lease(command)
            # set the directive and cancel active or pending
            # steps that have not yet been processed

            command.set_directive(directive)
            command.cancel_active_or_pending_steps()

            # append the new directive steps at the end
            # set command to active to start processing

            # Get the recipe mode
            mode = command.get_recipe_mode()
            directive = "commission" if command.is_directive_commission() else "decommission"

            try:
                steps = mode_steps_map[mode][directive]
                command.add_steps(steps)
            except KeyError as err:
                raise RecipeError(f"unexpected recipe mode or missing steps for mode: {mode}") from err

            Deployment.update_cmd_active(cmd=command)
            return command

        finally:
            ControlPlaneLeaseManager.discard_lease(command)

    @classmethod
    def delete_deployment(cls, uuid):
        """
        Delete the deployment if not busy.
        """

        deployment = Deployment.objects.get(uuid=uuid)
        command = deployment.get_cmd()

        try:
            ControlPlaneLeaseManager.acquire_lease(command)

            # TODO: add restrictions on whether a deployment is deletable
            # TODO: what if state in active, etc?  Sh

            if deployment.is_state_active():
                logger.warning(f"deleting active deployment / {uuid}")

            deployment.delete()

        finally:
            ControlPlaneLeaseManager.discard_lease(command)

    @classmethod
    def get_recipe_md5_hash(cls, recipe):
        # Not used for security — just a content fingerprint to detect recipe drift.
        return hashlib.md5(recipe.encode("utf-8"), usedforsecurity=False).hexdigest()

    @classmethod
    def process_eligible_deployments(cls):
        """
        This is the background processing entry point.
        Selects all deployments that are in 'active' state.
        For each deployment, process.
        """

        entries = Deployment.get_eligible_entries()
        for entry in entries:
            command = entry.get_cmd()

            try:
                cls.process_eligible_deployment(command=command)

            except OCIConnectionTimeoutEphemeralError as synopsis:
                cls.process_oci_client_timeout(synopsis)

            except ControlPlaneEphemeralError as synopsis:
                cls.process_ephemeral_exception(synopsis)

            except ControlPlaneError as error:
                logger.warning(error)
                command.log_error(error)
                Deployment.update_cmd_failed(command)

            except Exception as e:
                logger.exception(e)
                command.log_error(e)
                Deployment.update_cmd_failed(command)

    @classmethod
    def process_eligible_deployment(cls, command: Digest):
        """
        Acquire the deployment.
        An error is returned to caller if lease acquisition fails.
        """

        try:
            ControlPlaneLeaseManager.acquire_lease(command)
            cls.process_acquired_deployment(command)

        # any exit from this routine should
        # assure that leases are discarded

        finally:
            ControlPlaneLeaseManager.discard_lease(command)

    @classmethod
    def process_acquired_deployment(cls, command: Digest):
        """
        We have the deployment lease and the Deployment will be in active mode.
        Proceed down the steps list for directive.
        Every step (handler) has the change to evaluate current state.
        If a step returns True, it has completed its job, otherwise False means
        it needs time to finish.  Check again later!
        """

        try:
            # Handle SCHEDULED deployments - check if dependencies are satisfied
            deployment = Deployment.objects.get(pk=command.get_key())
            if deployment.state == Deployment.States.SCHEDULED:
                deployment_group_id = command.get_data("deployment_group_id")
                if deployment_group_id:
                    # Build resolved exports for this deployment
                    resolved_exports = cls._build_resolved_exports_for_deployment(deployment_group_id, command)

                    # Check if all dependencies are satisfied
                    if cls._are_all_dependencies_satisfied(command, resolved_exports):
                        logger.info(
                            f"Dependencies satisfied, activating scheduled deployment: "
                            f"{command.get_sub_deployment_name()}"
                        )
                        # Resolve placeholders in the recipe
                        command.resolve_recipe_placeholders(resolved_exports)
                        # Activate the deployment
                        Deployment.update_cmd_active(command)
                    else:
                        logger.debug(f"Dependencies not yet satisfied for: {command.get_sub_deployment_name()}")
                        return  # Exit early, dependencies not ready
                else:
                    logger.warning(f"SCHEDULED deployment without deployment_group_id: {command.get_uuid()}")
                    return

            command.assert_version_support(version)
            directive = command.get_directive()
            steps = command.get_steps()

            for step in steps:
                if command.is_step_done(step) or command.is_step_canceled(step):
                    continue

                step_name = step.get("name")
                logger.info(f"Step / {step_name} / {command.get_canonical_name()} / {command.get_uuid()} ")
                handler = handlers.get(command.get_step_name(step))

                # the handler contract:
                # return True if the step is completed and the control plane is free to move forward
                # Otherwise a handler returning False means the step is still active, in which case
                # the CP suspends any further processing of this deployment in this thread.

                if handler.handle_step(cmd=command) is True:
                    logger.debug(f"Deployment / {handler.get_display_name()} / completed")
                    command.set_step_done(step)
                else:
                    command.set_step_active(step)

                # the deployment contains the entire record for any given recipe.  It must be persisted
                # after each handler call to be sure updates are durably persisted.

                # Deployment.update_entry(command)
                nominal_deployment_state = handler.get_nominal_deployment_state(cmd=command)
                # command.set_step_deployment_state_change(step, nominal_deployment_state)
                Deployment.update_cmd_state(command, state=nominal_deployment_state)

                # If this deployment just reached a state that triggers dependency activation
                # and is part of a deployment group, trigger dependency activation for any dependent deployments
                if (
                    Deployment.should_trigger_dependency_activation(nominal_deployment_state)
                    and command.is_deployment_group_sub_deployment()
                ):
                    cls._handle_deployment_group_activation(command)

                ControlPlaneLeaseManager.reacquire_lease(command)

                # if the current step is still active (pending) proceed no further.

                if command.is_step_active(step):
                    return

            # IFF all step handlers reported True, the command should be marked as completed

            command.log_success(f"Directive / {directive} / completed")
            Deployment.update_cmd_completed(command)

        # any exit from this routine should assure the
        # command changes have been persisted to the database.

        finally:
            Deployment.update_entry(command)

    @classmethod
    def process_oci_client_timeout(cls, synopsis):
        """
        This is called when the sentinel encounters a timeout exception.  We respond by
        re-initializing SDK and API clients as a defensive / resiliency measure.
        The main point is that we do not want ephemeral errors to appear in the deployment digest logs.
        """

        logger.warning(synopsis)
        restart_k8s_client()
        restart_oci_client()

    @classmethod
    def process_ephemeral_exception(cls, synopsis):
        """
        This is a generic ephemeral message according to the sentinel.  Simply log a warning.
        The normal periodic cycles should allow this to clear up.
        The main point is that we do not want ephemeral errors to appear in the deployment digest logs.
        """

        logger.warning(synopsis)


class ControlPlaneLeaseManager:
    local_leases = {}

    """
    only one process can actively process a deployment at a time.
    A lease is a deployment table column with a random UUID generated by the worker thread.
    An expiration date is returned.

    If acquired:
        the worker thread can proceed with a pass at processing the command steps.
        the worker thread updates the deployment in DB with new data, logs etc.
        the deployment update has a side effect of renewing the lease.

    Timeouts:
        if an API or other time-out occurs, the worker records
        the state and relinquishes the deployment (discards the lease).
        That allows another process thread to acquire and try again at a later point in time.

    Errors:
        if an error is encountered, the worker records state as 'error' and relinquishes the deployment (discards
        the lease).
        The user must examine the problem, fix it and then clear the deployment state back to 'active'.
        In that case, the deployment will be eligible to resume where it left off.

    After completing a pass:
        the worker thread should explicitly discard the deployment.

    Abandoned leases:
        If a worker thread fails to release a deployment, another thread can acquire the deployment after the expiration
        time period has elapsed.
    """

    @classmethod
    def acquire_lease(cls, command: Digest):
        passes = 0
        max_attempts = 5
        wait_between_attempts_secs = 1
        uuid = command.get_data("uuid", required=True)

        while passes < max_attempts:
            passes += 1
            ident = threading.get_ident()
            current_holder = cls.local_leases.get(uuid)

            if current_holder is None:
                cls.local_leases[uuid] = ident
                return

            if current_holder == ident:
                return

            logger.warning(f"lease busy / waiting pass {passes} / {uuid}")
            time.sleep(wait_between_attempts_secs)

        raise LeaseBusyError(f"unable to acquire lease / {uuid} ")

    @classmethod
    def reacquire_lease(cls, command: Digest):
        """
        called when we already have the lease (or at least had it at one point.
        simply confirms this thread is the owner and extends the expiration time out.
        """

        cls.acquire_lease(command)

    @classmethod
    def discard_lease(cls, command: Digest):
        """ """

        ident = threading.get_ident()
        uuid = command.get_data("uuid", required=True)
        current_holder = cls.local_leases.get(uuid)

        if current_holder is None:
            return

        if current_holder == ident:
            del cls.local_leases[uuid]
            return

        raise LeaseCollisionError(f"unable to discard lease / another thread owns it !! / {uuid} ")

    @classmethod
    def reclaim_lease_orphans(cls):
        """
        Selects all deployments that are in LEASED state but with an expired lease.
        This should rarely (hopefully never) take place
        """
        # TODO implement me (only required if we run more than one kubernetes pod replica)
        # TODO in that case, the lease logic has to be implemented via database mutex pattern.
        pass


class ControlPlaneBackgroundProcessor:
    """
    Runs a background thread to process deployments that are in active state.
    NOTE: there are two ways background processing can occur.  The primary means is through Django
    manage.py
    """

    monitor_thread = None
    processor_thread = None
    passes = 0
    passes_tracker = None

    @classmethod
    def initialize(cls):
        """
        Initialize background processing if enabled.
        """

        if settings.CP_BACKGROUND_PROCESSING_ENABLED:
            cls.start_threads()

    @classmethod
    def start_threads(cls):
        """
        Background processing runs only within a single daemon thread
        TODO: enhance and test lease logic to assure it is threadsafe
        """

        if cls.processor_thread:
            logger.warning("background processing / already initiated / ok")
            return cls.processor_thread

        logger.info("background processing / daemon threads initiated")

        cls.processor_thread = threading.Thread(target=cls.background_processor, daemon=True)
        cls.processor_thread.start()

        cls.monitor_thread = threading.Thread(target=cls.thread_monitor, daemon=True)
        cls.monitor_thread.start()

        return cls.processor_thread

    @classmethod
    def background_processor(cls):
        """
        Daemon thread method ... this should execute forever.
        """

        try:
            while True:
                cls.passes += 1
                time.sleep(int(settings.CP_BACKGROUND_INTERVAL_SECONDS))
                ControlPlaneManager.process_eligible_deployments()

                if cls.passes % 100 == 0:
                    logger.info(f"background_processor / passes / {cls.passes}")

                if cls.passes > settings.CP_BACKGROUND_TERMINATE_AFTER_N_PASSES:
                    logger.info(f"background_processor / passes / {cls.passes} / {os.getpid()}")
                    cls.terminate_process()

        except Exception as ex:
            logger.critical(f"background_processor / {str(ex)}")
            logger.exception(ex)
            cls.terminate_process()

    @classmethod
    def thread_monitor(cls):
        """ """

        try:
            while True:
                time.sleep(int(settings.CP_THREAD_MONITOR_INTERVAL_SECONDS))

                # threads = threading.enumerate()
                # for thread in threads:
                #     logger.info(f'thread_monitor / {thread.name} / alive / {thread.is_alive()}')

                cls.background_health_check()

        except Exception as ex:
            logger.error(f"thread_monitor / {str(ex)}")
            logger.exception(ex)
            cls.terminate_process()

    @classmethod
    def background_health_check(cls):
        """
        If the thread_monitor sees that the passes number is not changing, exit immediately.
        rely on the Kubernetes scheduler logic to restart the pod for us.
        """

        if cls.passes == cls.passes_tracker:
            logger.critical(f"background_health_check / STALLED / processing halted after {cls.passes_tracker} passes")
            cls.terminate_process()

        logger.info(f"background_health_check / normal / passes / {cls.passes} / tracker / {cls.passes_tracker}")
        cls.passes_tracker = cls.passes

    @classmethod
    def terminate_process(cls):
        """
        This method is called when background processing has encountered a critical / unrecoverable
        condition or logic that triggers a mandatory restart of the process.
        Exit the process (not this thread)
        """
        logger.critical(f"terminate_process / terminating / {os.getpid()}")
        os.kill(os.getpid(), signal.SIGINT)


class ControlPlaneValidator:
    @classmethod
    def initialize(cls):
        logger.info(f"Corrino / version / {settings.CONTROL_PLANE_VERSION}")
        cls.validate()

    @classmethod
    def validate(cls):
        cls.validate_steps_list(service_commission_steps)
        cls.validate_steps_list(service_decommission_steps)
        cls.validate_steps_list(job_commission_steps)
        cls.validate_steps_list(job_decommission_steps)

    @classmethod
    def validate_steps_list(cls, steps_list):
        for step in steps_list:
            handler_name = Digest.get_step_name(step)
            if handlers.get(handler_name) is None:
                raise ControlPlaneError(f"handler implementation not found / {handler_name}")


ControlPlaneValidator.initialize()
ControlPlaneBackgroundProcessor.initialize()
