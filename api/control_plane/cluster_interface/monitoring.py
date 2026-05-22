# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Manifest / deployment-pod health monitoring for :class:`ClusterInterface`.

The 5 methods in this module answer two questions during a deployment's
``MONITORING`` phase:

  1. **Are the Kubernetes resources we created still healthy?**
     :meth:`ManifestMonitoringMixin.monitor_manifest_health` walks every
     resource recorded on a ``cmd``'s context and asks each one's k8s API
     about its current status. The per-kind condition-parsing helpers
     :meth:`is_resource_healthy` (Deployments, Services, PVCs, Ingresses,
     CRDs) and :meth:`is_job_healthy` (Jobs) reduce the k8s API's
     conditions/status shape to a single ``bool`` + a summary string.

  2. **Are the Pods backing the Deployment actually ready?**
     :meth:`monitor_kubernetes_deployment` and the helper it delegates to,
     :meth:`check_kubernetes_deployment_pods`, complement the resource-level
     check by asking the pod API directly — useful when the Deployment
     object itself reports healthy but its pods are still rolling.

These methods read ``cls.CRD_PLURAL_NAMES`` (still on ``ClusterInterface``)
and the rest only use the helpers in this mixin, so they live cleanly here
without any caller having to change.
"""

import logging

from kubernetes.client.rest import ApiException

from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError
from api.sdk.k8s_dao import KubernetesDao

logger = logging.getLogger("control")


class ManifestMonitoringMixin:
    """Health monitoring for the resources a Digest's manifest produced."""

    @classmethod
    def monitor_manifest_health(cls, cmd: Digest, context_key):
        # if not deployed, nothing to do -- return True

        if cmd.is_manifest_deployed(context_key=context_key) is False:
            logger.debug(f"{context_key} / not deployed / skipping")
            return True

        if cmd.is_dry_run():
            logger.debug(f"{context_key} / dry run / skipping")
            return True

        is_healthy = True
        resources = cmd.get_context_data(context_key=context_key, data_key="resources")
        summary = []

        if resources is None:
            logger.warning(f"no resources found / context key {context_key} / {cmd.get_uuid()}")
            return is_healthy

        for resource in resources:
            kind = resource.get("kind")
            name = resource.get("name")
            namespace = resource.get("namespace")
            group = resource.get("group")
            version = resource.get("version")

            try:
                if kind == "Deployment":
                    result, error = KubernetesDao.get_deployment_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, error)

                elif kind == "Service":
                    result = KubernetesDao.get_service_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, None)

                elif kind == "Job":
                    result = KubernetesDao.get_job_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_job_healthy(summary, resource, result.status)

                elif kind == "PersistentVolumeClaim":
                    result = KubernetesDao.get_pvc_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, None)

                elif kind == "Ingress":
                    result = KubernetesDao.get_ingress_status(name=name, namespace=namespace)
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.status, None)

                elif kind in cls.CRD_PLURAL_NAMES:
                    crd_plural_name = cls.CRD_PLURAL_NAMES[kind]
                    # Result is a dict here, which is different than other APIs.
                    result = KubernetesDao.get_cluster_scoped_custom_object_status(
                        name=name, namespace=namespace, group=group, version=version, crd_plural_name=crd_plural_name
                    )
                    is_healthy &= cls.is_resource_healthy(summary, resource, result.get("status", False), None)

                else:
                    msg = f"{kind} / {name} / {namespace} / unexpected resource kind"
                    raise ControlPlaneError(msg)

            except ApiException as ae:
                logger.warning(str(ae))
                resource["healthy"] = False
                resource["status"] = f"{ae.status} / {ae.reason} "

        if len(summary) > 0:
            combined_message = " ".join(summary)
            cmd.add_log(f"Monitor / issues / {combined_message}")
        else:
            cmd.add_log("Monitor / nominal")

        return is_healthy

    @classmethod
    def monitor_kubernetes_deployment(cls, cmd: Digest, context_key):
        if cmd.is_manifest_deployed(context_key=context_key) is False:
            logger.debug(f"{context_key} / not deployed / skipping")
            return True

        if cmd.is_dry_run():
            logger.debug(f"{context_key} / dry run / skipping")
            return True

        resources = cmd.get_context_data(context_key=context_key, data_key="resources")

        if resources is None:
            logger.warning(f"no resources found / context key {context_key} / {cmd.get_uuid()}")
            return True

        for resource in resources:
            kind = resource.get("kind")
            name = resource.get("name")
            namespace = resource.get("namespace")

            try:
                if kind == "Deployment":
                    is_ready = cls.check_kubernetes_deployment_pods(cmd=cmd, name=name, namespace=namespace)
                    return is_ready
            except ApiException as ae:
                logger.warning(str(ae))
                resource["healthy"] = False
                resource["status"] = f"{ae.status} / {ae.reason} "
        return False

    @classmethod
    def check_kubernetes_deployment_pods(cls, cmd: Digest, name, namespace):
        """For a deployment, we also need to check the pods."""
        pods = KubernetesDao.get_pod_list_by_label_selector(
            namespace=namespace, label_selector=f"corrino/deployment-uuid={cmd.get_uuid()}"
        )
        all_ready = True
        for pod in pods:
            pod_status = pod.status
            container_statuses = pod_status.container_statuses
            if container_statuses is None:
                logger.debug(f"No container statuses found for pod {pod.metadata.name}")
                return False
            for container_status in container_statuses:
                container_ready = container_status.ready
                logger.debug(f"Container started: {container_status.started}")
                logger.debug(f"Container ready: {container_status.ready}")
                all_ready &= container_ready

        return all_ready

    @classmethod
    def is_resource_healthy(cls, summary, resource, status, errors):
        is_healthy = True
        details = []

        if errors:
            is_healthy &= False
            details.append(errors)

        # Some k8s SDK APIs return status as a dict, while others return an object.
        conditions = status.get("conditions", []) if isinstance(status, dict) else getattr(status, "conditions", [])

        if conditions:
            for condition in conditions:
                # The same applies to all underlying objects.
                # If it's a dict, get the key. If it's an object, get the field.
                cond_type = condition.get("type", "") if isinstance(condition, dict) else getattr(condition, "type", "")
                cond_status = (
                    condition.get("status", "") if isinstance(condition, dict) else getattr(condition, "status", "")
                )
                cond_message = (
                    condition.get("message", "") if isinstance(condition, dict) else getattr(condition, "message", "")
                )
                cond_reason = (
                    condition.get("reason", "") if isinstance(condition, dict) else getattr(condition, "reason", "")
                )

                is_healthy &= cond_status == "True"
                detail = f"{cond_type} is {cond_status} / {cond_message} / {cond_reason}"
                details.append(detail)

        resource["status"] = details
        resource["healthy"] = is_healthy

        kind = resource.get("kind")
        name = resource.get("name")

        if not is_healthy:
            summary.append(f"{kind} {name} unhealthy! ... ")

        return is_healthy

    @classmethod
    def is_job_healthy(cls, summary, resource, status):
        resource["is_active"] = status.active
        resource["is_failed"] = status.failed
        resource["is_succeeded"] = status.succeeded
        resource["is_terminating"] = status.terminating
        resource["conditions"] = list()

        if status.conditions:
            for condition in status.conditions:
                cond_descriptor = f"{condition.type} / {condition.message} / {condition.reason}"
                resource["conditions"].append(cond_descriptor)

        is_healthy = status.failed is None or status.failed is False

        if not is_healthy:
            kind = resource.get("kind")
            name = resource.get("name")
            summary.append(f"{kind} {name} unhealthy! ... ")

        resource["healthy"] = is_healthy
        return is_healthy
