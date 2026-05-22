# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Manifest lifecycle for :class:`ClusterInterface`.

The 6 methods here drive a single concern: take a per-deployment context
(``cmd``, ``context_key``) and either *render + apply* the Kubernetes
manifest for it, or *delete* the resources it previously created.

  - :meth:`ManifestLifecycleMixin.generate_manifest` —
    render the template into a YAML string and persist a copy.
  - :meth:`apply_manifest_if_needed` — apply a standard manifest (Deployment,
    Service, Ingress, ConfigMap, …).
  - :meth:`apply_manifest_cluster_scoped_crd_if_needed` — apply a
    cluster-scoped custom resource (Kueue ClusterQueue, Cohort, …).
  - :meth:`apply_manifest_namespace_scoped_crd_if_needed` — apply a
    namespaced custom resource (LocalQueue, KongConsumer, …).
  - :meth:`delete_manifest_if_needed` — tear down whatever the apply step
    created, recorded in ``cmd``'s context.
  - :meth:`mark_manifest_resource_deleted` — small bookkeeping helper used
    by ``delete_manifest_if_needed`` to update a resource's status entry.

These methods read shared state from :class:`ClusterInterface` (``cls.CRD_PLURAL_NAMES``,
``cls.build_storage_volume_handle``) via MRO, so this is a **mixin** rather
than a standalone class. ``ClusterInterface`` mixes it in; the 25+ handler
callers that already use ``ClusterInterface.apply_manifest_if_needed`` /
etc. keep working unchanged.
"""

import logging

from kubernetes.client.rest import ApiException

from api.control_plane.digest import Digest
from api.exceptions import ControlPlaneError, ProvisioningError
from api.models.manifest import Manifest
from api.sdk.k8s_dao import KubernetesDao
from utils import JsonUtil
from utils.utils_yaml import YamlUtil

logger = logging.getLogger("control")


class ManifestLifecycleMixin:
    """Render / apply / delete Kubernetes manifests for a Digest context."""

    @classmethod
    def generate_manifest(cls, cmd: Digest, context_key):
        cls.build_storage_volume_handle(cmd)
        template_name = cmd.get_template_name(context_key=context_key)
        recipe = cmd.get_recipe()
        internals = cmd.get_internals()
        identifiers = cmd.get_identifiers()

        yaml_manifest = YamlUtil.render_yaml_from_template(
            template_name=template_name, variables=recipe, internals=internals, identifiers=identifiers
        )

        # persist generated yaml manifests to database and local file system.
        YamlUtil.save_generated_yaml(cmd.get_manifest_audit_filename(context_key=context_key), yaml_manifest)
        manifest = Manifest(uuid=cmd.get_uuid(), yaml=yaml_manifest)
        manifest.save()
        return yaml_manifest

    @classmethod
    def apply_manifest_if_needed(cls, cmd: Digest, context_key):
        """ """

        # if a deployment name exists, that signifies a prior deployment.
        # if present, we have nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key):
            logger.debug(f"{context_key} / already deployed / skipping")
            return True

        # generate the manifest
        yaml_manifest = cls.generate_manifest(cmd=cmd, context_key=context_key)

        if cmd.is_dry_run():
            logger.debug(f"{context_key} / dry run / skipping")
            return True

        # convert manifest to YAML objects.
        # deploy manifest to kubernetes cluster.

        yaml_objects = YamlUtil.load_all_yaml(yaml_manifest)
        result_list, error_list = KubernetesDao.create_from_yaml_objects(yaml_objects=yaml_objects)
        # result_list, error_list = KubernetesDao.create_from_file(yaml_file=yaml_filepath)

        if error_list:
            logger.debug(error_list)
            for error in error_list:
                body = JsonUtil.loads(error.body)
                cmd.log_error(body)
            raise ProvisioningError("unable to deploy recipe")

        # mark manifest within current context as 'deployed' upon success.

        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)

        resources = []

        for result in result_list:
            cmd.add_context_data(context_key=context_key, data_key="resources", value=resources)

            for k8s_object in result:
                kind = k8s_object.kind
                metadata = k8s_object.metadata
                name = metadata.name
                namespace = metadata.namespace
                # creation_timestamp = metadata.creation_timestamp

                descriptor = {
                    "kind": kind,
                    "name": name,
                    "namespace": namespace,
                    # "creation_timestamp": str(creation_timestamp)
                }
                resources.append(descriptor)
                cmd.add_log(f"{kind} / {name} / deployed")

        return True

    # TODO: Merge this method with the apply_manifest_namespace_scoped_crd_if_needed and apply_manifest_if_needed
    # method and handle any necessary data munging in a separate method. Create a common method that handles whether
    # the k8s API should use the custom object create, or the standard object create. Make a jira and put ticket num
    # here. https://jira.oraclecorp.com/jira/browse/OCIAI-458
    @classmethod
    def apply_manifest_cluster_scoped_crd_if_needed(cls, cmd: Digest, context_key, crd_plural_name: str):
        """
        Creates a cluster-scoped custom resource in Kubernetes.
        Unlike namespaced custom resources, these exist outside of any namespace.
        """

        if cmd.is_manifest_deployed(context_key=context_key):
            logger.debug(f"{context_key} / already deployed / skipping")
            return True

        yaml_manifest = cls.generate_manifest(cmd=cmd, context_key=context_key)

        # Use load_all_yaml to support templates with multiple resources
        yaml_documents = YamlUtil.load_all_yaml(yaml_manifest)

        # Initialize resources list to track created resources
        resources = []
        cmd.add_context_data(context_key=context_key, data_key="resources", value=resources)

        for yaml_data in yaml_documents:
            if not yaml_data:  # Skip empty documents
                continue

            api_version = yaml_data.get("apiVersion", "")
            group, version = api_version.split("/") if "/" in api_version else (api_version, None)
            metadata = yaml_data.get("metadata", {})
            name = metadata.get("name", "")

            # For cluster-scoped resources, we don't include a namespace
            result_dict, error_list = KubernetesDao.create_cluster_custom_object(
                group=group, version=version, crd_plural_name=crd_plural_name, yaml_objects=yaml_data
            )

            if error_list:
                logger.debug(error_list)
                for error in error_list:
                    body = JsonUtil.loads(error.body)
                    cmd.log_error(body)
                raise ProvisioningError(f"unable to deploy cluster-scoped custom resource: {name}")

            # Add each successfully created resource to the resources list
            api_version = result_dict.get("apiVersion")
            group, version = api_version.split("/") if "/" in api_version else (api_version, None)
            kind = result_dict.get("kind")
            metadata = result_dict.get("metadata")
            name = metadata.get("name")

            descriptor = {"kind": kind, "name": name, "group": group, "version": version}

            resources.append(descriptor)
            cmd.add_log(f"{kind} / {name} / deployed")

        # Mark manifest as deployed after all resources are created
        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)
        return True

    # TODO: Merge this method with the apply_manifest_cluster_scoped_crd_if_needed and apply_manifest_if_needed
    # method and handle any necessary data munging in a separate method. Create a common method that handles whether
    # the k8s API should use the custom object create, or the standard object create. Make a jira and put ticket num
    # here. https://jira.oraclecorp.com/jira/browse/OCIAI-458
    @classmethod
    def apply_manifest_namespace_scoped_crd_if_needed(cls, cmd: Digest, context_key, crd_plural_name: str):
        """ """

        # if a deployment name exists, that signifies a prior deployment.
        # if present, we have nothing to do here.

        if cmd.is_manifest_deployed(context_key=context_key):
            logger.debug(f"{context_key} / already deployed / skipping")
            return True

        # generate the manifest
        yaml_manifest = cls.generate_manifest(cmd=cmd, context_key=context_key)
        yaml_data = YamlUtil.load_yaml(yaml_manifest)
        api_version = yaml_data.get("apiVersion", "")
        group, version = api_version.split("/") if "/" in api_version else (api_version, None)
        metadata = yaml_data.get("metadata", {})
        name = metadata.get("name", "")
        namespace = metadata.get("namespace", "default")

        result_dict, error_list = KubernetesDao.create_namespaced_custom_object(
            group=group, version=version, namespace=namespace, crd_plural_name=crd_plural_name, yaml_objects=yaml_data
        )

        if error_list:
            logger.debug(error_list)
            for error in error_list:
                body = JsonUtil.loads(error.body)
                cmd.log_error(body)
            raise ProvisioningError("unable to deploy recipe")

        # mark manifest within current context as 'deployed' upon success.

        cmd.set_manifest_deployed(context_key=context_key, is_deployed=True)

        resources = []

        cmd.add_context_data(context_key=context_key, data_key="resources", value=resources)

        api_version = result_dict.get("apiVersion")
        group, version = api_version.split("/") if "/" in api_version else (api_version, None)
        kind = result_dict.get("kind")
        metadata = result_dict.get("metadata")
        name = metadata.get("name")
        namespace = metadata.get("namespace")

        descriptor = {"kind": kind, "name": name, "namespace": namespace, "group": group, "version": version}

        resources.append(descriptor)
        cmd.add_log(f"{kind} / {name} / deployed")
        return True

    @classmethod
    def delete_manifest_if_needed(cls, cmd: Digest, context_key):
        if cmd.is_manifest_deployed(context_key=context_key) is False:
            return True

        resources = cmd.get_context_data(context_key=context_key, data_key="resources")
        if resources is None:
            logger.warning(f"context / {context_key} / no resources found / {cmd.get_uuid()}")
            return True

        is_successful = True
        resource_handlers = {
            "Deployment": lambda n, ns: KubernetesDao.delete_deployment(name=n, namespace=ns),
            "Service": lambda n, ns: KubernetesDao.delete_service(name=n, namespace=ns),
            "Job": lambda n, ns: KubernetesDao.delete_job(name=n, namespace=ns),
            "PersistentVolumeClaim": lambda n, ns: KubernetesDao.delete_pvc(name=n, namespace=ns),
            "PersistentVolume": lambda n, _: KubernetesDao.delete_pv(name=n),
            "Ingress": lambda n, ns: KubernetesDao.delete_ingress(name=n, namespace=ns),
            "Namespace": lambda n, _: KubernetesDao.delete_namespace(name=n),
            "Secret": lambda n, ns: KubernetesDao.delete_secret(name=n, namespace=ns),
            "ConfigMap": lambda n, ns: KubernetesDao.delete_configmap(name=n, namespace=ns),
        }

        for resource in resources:
            kind = resource.get("kind")
            name = resource.get("name")
            namespace = resource.get("namespace")
            group = resource.get("group")
            version = resource.get("version")

            try:
                if kind in cls.CRD_PLURAL_NAMES:
                    crd_plural_name = cls.CRD_PLURAL_NAMES[kind]
                    # Check if the resource has a namespace - if not, it's cluster-scoped
                    if namespace:  # namespace scoped crd
                        status_result = KubernetesDao.delete_namespaced_custom_object(
                            group=group,
                            version=version,
                            name=name,
                            namespace=namespace,
                            crd_plural_name=crd_plural_name,
                        )
                    else:  # cluster scoped crd
                        status_result = KubernetesDao.delete_cluster_custom_object(
                            group=group, version=version, name=name, crd_plural_name=crd_plural_name
                        )
                    logger.debug(f"CRD deletion status for {kind}/{name}: {status_result}")
                    status = status_result.get("status", "Failed")
                elif kind in resource_handlers:
                    status_result = resource_handlers[kind](name, namespace)
                    logger.debug(f"Resource deletion status for {kind}/{name}: {status_result}")
                    status = status_result.status
                else:
                    raise ControlPlaneError(f"{kind} / {name} / unexpected kind")

                success = status == "Success"
                cls.mark_manifest_resource_deleted(cmd, kind, name, resource, success)
                is_successful &= success

            except ApiException as ae:
                if ae.status == 404:
                    cls.mark_manifest_resource_deleted(cmd, kind, name, resource, True)
                    continue
                raise ae

        if is_successful:
            cmd.set_manifest_deployed(context_key=context_key, is_deployed=False)
            return True

        return False

    @classmethod
    def mark_manifest_resource_deleted(cls, cmd, kind, name, resource, is_successful):
        if is_successful:
            resource["status"] = "deleted"
            resource["healthy"] = None
            cmd.add_log(f"{kind} / {name} / successfully deleted")
        else:
            cmd.add_log(f"{kind} / {name} / deletion pending")
