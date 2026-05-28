# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from kubernetes.client.rest import ApiException

from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
from api.exceptions import ProvisioningError
from api.handlers.abstract_handler import AbstractHandler
from api.models.deployment import Deployment
from api.sdk.k8s_dao import KubernetesDao

logger = logging.getLogger("corrino")

context = "recipe_pvc"
manifest_type = "deployment"
template_name = "recipe_pvc_template.yaml"

# Matches the storageClassName hardcoded in recipe_pvc_template.yaml.
# Used to validate that a reused PVC's storage class matches what the recipe would have created.
PVC_STORAGE_CLASS = "oci-bv"

# recipe_pvc_template.yaml omits metadata.namespace, so PVCs land in "default" via
# the kubernetes client's create_from_yaml fallback. The existence check must look there too.
PVC_NAMESPACE = "default"


class RecipePVCCommissionHandler(AbstractHandler):
    """
    Handler for creating Persistent Volume Claims (PVCs) for stateful workloads.
    """

    @classmethod
    def get_display_name(cls):
        return "Recipe PVC"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Create PVCs if the recipe declares any. When ``use_existing_pvc`` is true,
        reuse any PVC of the same name that already exists in the namespace
        (validating size + storageClass match) and only create the rest.
        """
        logger.debug("RecipePVCCommissionHandler / handling step")

        if not cmd.get_recipe_pvcs_list():
            logger.debug("RecipePVCCommissionHandler / no PVCs declared / skipping")
            return True

        # Use the built PVC descriptors from internals — they carry
        # ``volume_size_in_gbs_with_units`` which the template needs. The raw
        # recipe list does not.
        internals = cmd.get_internals()
        pvcs = internals.get("pvcs", [])

        pvcs_to_create = cls._partition_pvcs(cmd=cmd, pvcs=pvcs) if cmd.should_use_existing_pvcs() else pvcs
        internals["pvcs_to_create"] = pvcs_to_create

        if not pvcs_to_create:
            cmd.add_log(f"RecipePVCCommissionHandler / all {len(pvcs)} PVC(s) reused from existing / nothing to create")
            return True

        cmd.add_log(f"RecipePVCCommissionHandler / creating {len(pvcs_to_create)} of {len(pvcs)} PVC(s)")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)

    @classmethod
    def _partition_pvcs(cls, cmd: Digest, pvcs: list) -> list:
        """
        Return the subset of ``pvcs`` that need to be created. Each PVC already
        present in the namespace is validated against the recipe and reused;
        any mismatch raises ``ProvisioningError`` so the deploy fails fast
        rather than binding a pod to an unexpected volume.
        """
        to_create = []
        for pvc in pvcs:
            name = pvc.get("name")
            try:
                existing = KubernetesDao.get_pvc(name=name, namespace=PVC_NAMESPACE)
            except ApiException as ae:
                if ae.status == 404:
                    to_create.append(pvc)
                    continue
                raise

            cls._validate_existing_pvc_matches(pvc=pvc, existing=existing)
            cmd.add_log(f"RecipePVCCommissionHandler / reusing existing PVC / {name}")

        return to_create

    @classmethod
    def _validate_existing_pvc_matches(cls, pvc: dict, existing) -> None:
        name = pvc.get("name")
        recipe_size = pvc.get("volume_size_in_gbs_with_units")

        existing_size = None
        if existing.spec and existing.spec.resources and existing.spec.resources.requests:
            existing_size = existing.spec.resources.requests.get("storage")
        existing_class = existing.spec.storage_class_name if existing.spec else None

        if existing_size != recipe_size:
            raise ProvisioningError(
                f"PVC {name} already exists with size {existing_size}; recipe declares {recipe_size}. "
                "Refusing to attach to a mismatched volume."
            )
        if existing_class != PVC_STORAGE_CLASS:
            raise ProvisioningError(
                f"PVC {name} already exists with storageClass {existing_class}; "
                f"recipe declares {PVC_STORAGE_CLASS}. Refusing to attach to a mismatched volume."
            )


class RecipePVCDecommissionHandler(AbstractHandler):
    """
    Handler for deleting Persistent Volume Claims (PVCs).
    """

    @classmethod
    def get_display_name(cls):
        return "Recipe PVC"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Delete PVCs if they were created, unless marked to retain.
        """
        logger.debug("RecipePVCDecommissionHandler / handling step")

        # Only process if recipe had PVCs
        pvcs = cmd.get_recipe_pvcs_list()
        if not pvcs or len(pvcs) == 0:
            logger.debug("RecipePVCDecommissionHandler / no PVCs to delete / skipping")
            return True

        # Check if all PVCs should be retained (object-level flag)
        should_retain = cmd.should_retain_pvcs_after_undeploy()

        if should_retain:
            cmd.add_log(f"RecipePVCDecommissionHandler / all {len(pvcs)} PVC(s) marked to retain / skipping deletion")
            return True

        # Delete all PVCs
        cmd.add_log(f"RecipePVCDecommissionHandler / deleting {len(pvcs)} PVC(s)")
        cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
        cmd.set_template_name(context_key=context, name=template_name)
        return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
