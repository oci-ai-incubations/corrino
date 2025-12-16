from django.conf import settings
from kubernetes import utils
from kubernetes.client.models import V1Pod, CoreV1EventList, V1PriorityClass
from datetime import datetime
import logging
from typing import Dict, Tuple
import yaml

from api.control_plane.sentinel import control_plane_sentinel
from api.sdk.k8s_client import get_k8s_client, get_k8s_apps_api, get_k8s_core_api, get_k8s_networking_api, \
    get_k8s_batch_api, get_k8s_version_api, get_k8s_custom_object_api, get_k8s_scheduling_api
logger = logging.getLogger("sdk")


class KubernetesDao(object):

    # ---------------------------------
    #  Cluster Methods
    # ---------------------------------

    kubernetes_version = None

    @classmethod
    @control_plane_sentinel(label='get_kubernetes_version')
    def get_kubernetes_version(cls):
        if cls.kubernetes_version is None:
            cls.kubernetes_version = get_k8s_version_api().get_code().git_version
            logger.info(f'cluster kubernetes_version / {cls.kubernetes_version}')

        return cls.kubernetes_version

    # ---------------------------------
    #  Namespace Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='list_namespaces')
    def list_namespaces(cls):
        """
        List all namespaces in the cluster.
        Returns list of namespace objects.
        """
        ret = get_k8s_core_api().list_namespace()
        return ret.items

    # ---------------------------------
    #  Deployment Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_deployment')
    def get_deployment(cls, name, namespace):
        result = get_k8s_apps_api().read_namespaced_deployment(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label='get_deployment_status')
    def get_deployment_status(cls, name, namespace) -> tuple:

        try:
            result = get_k8s_apps_api().read_namespaced_deployment_status(name=name, namespace=namespace)
            return result, None

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error

    @classmethod
    @control_plane_sentinel(label="restart_deployment")
    def restart_deployment(cls, name, namespace):
        deployment = get_k8s_apps_api().read_namespaced_deployment(name=name, namespace=namespace)
        deployment.spec.template.metadata.annotations = \
            {"kubectl.kubernetes.io/restartedAt": datetime.now().isoformat()}
        result = \
            get_k8s_apps_api().replace_namespaced_deployment(name=name, namespace=namespace, body=deployment)
        return result

    # ---------------------------------
    #  Service Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_service_list_all')
    def get_service_list_all(cls):
        ret = get_k8s_core_api().list_service_for_all_namespaces(watch=False)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_service')
    def get_service(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_service(name=name, namespace=namespace)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_service_status')
    def get_service_status(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_service_status(name=name, namespace=namespace)
        return ret
    
    @classmethod
    @control_plane_sentinel(label="get_service_namespace")
    def get_service_namespace_by_service_name(cls, service_name):
        services = get_k8s_core_api().list_service_for_all_namespaces()
        for service in services.items:
            if service.metadata.name == service_name:
                return service.metadata.namespace
        return None


    # ---------------------------------
    #  Job Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_job_status')
    def get_job_status(cls, name, namespace):

        result = get_k8s_batch_api().read_namespaced_job_status(name=name, namespace=namespace)
        return result


    # ---------------------------------
    #  Configmap Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_config_map_list_all')
    def get_config_map_list_all(cls):
        ret = get_k8s_core_api().list_config_map_for_all_namespaces(watch=False)
        return ret.items


    @classmethod
    @control_plane_sentinel(label='get_config_map_list')
    def get_config_map_list(cls, namespace):
        ret = get_k8s_core_api().list_namespaced_config_map(namespace=namespace)
        return ret.items


    # ---------------------------------
    #  Node Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_node')
    def get_node(cls, name):
        ret = get_k8s_core_api().read_node(name=name)
        return ret

    @classmethod
    @control_plane_sentinel(label='list_nodes')
    def list_nodes(cls, label_selector=None):
        ret = get_k8s_core_api().list_node(label_selector=label_selector)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_node_status')
    def get_node_status(cls, name):
        ret = get_k8s_core_api().read_node_status(name=name)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_node_labels')
    def get_node_labels(cls, name):
        node = get_k8s_core_api().read_node(name=name)
        return node.metadata.labels

    # ---------------------------------
    # Pod Methods
    # ---------------------------------


    @classmethod
    @control_plane_sentinel(label='get_pod_list_all')
    def get_pod_list_all(cls):
        ret = get_k8s_core_api().list_pod_for_all_namespaces(watch=False)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_pod_list_all')
    def get_pod_list_namespaced(cls, namespace):
        ret = get_k8s_core_api().list_namespaced_pod(namespace=namespace, watch=False)
        return ret.items
    
    @classmethod
    @control_plane_sentinel(label='get_pod_list_by_label_selector')
    def get_pod_list_by_label_selector(cls, namespace, label_selector):
        ret = get_k8s_core_api().list_namespaced_pod(namespace=namespace, label_selector=label_selector)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_pod')
    def get_pod(cls, name, namespace) -> V1Pod:
        ret = get_k8s_core_api().read_namespaced_pod(name=name, namespace=namespace)
        # ret is of type V1Pod: https://github.com/kubernetes-client/python/blob/master/kubernetes/docs/V1Pod.md
        return ret


    @classmethod
    @control_plane_sentinel(label='get_pod_labels')
    def get_pod_labels(cls, name, namespace) -> Dict[str, str]:
        pod = cls.get_pod(name, namespace)
        return pod.metadata.labels

    @classmethod
    @control_plane_sentinel(label='get_pod_log')
    def get_pod_log(cls, name, namespace, container=None) -> str:
        """
        Get logs for a pod. If container is specified, get logs for that container.
        For pods with multiple containers, container name is required.
        """
        if container:
            ret = get_k8s_core_api().read_namespaced_pod_log(
                name=name, 
                namespace=namespace,
                container=container
            )
        else:
            # Try to get logs without specifying container (works for single-container pods)
            ret = get_k8s_core_api().read_namespaced_pod_log(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_pod_status')
    def get_pod_status(cls, name, namespace) -> V1Pod:
        ret = get_k8s_core_api().read_namespaced_pod_status(name=name, namespace=namespace)
        return ret
    

    @classmethod
    @control_plane_sentinel(label='get_pod_events')
    def get_pod_events(cls, pod_name: str, namespace: str) -> CoreV1EventList:
        field_selector = f"involvedObject.name={pod_name}"
        logger.debug(f"{field_selector=}")
        ret = get_k8s_core_api().list_namespaced_event(namespace=namespace, field_selector=field_selector)
        logger.debug(f"{ret=}")
        return ret
    
    @classmethod
    @control_plane_sentinel(label='describe_pod')
    def describe_pod(cls, pod_name: str, namespace: str) -> Tuple[V1Pod, CoreV1EventList]:
        v1 = get_k8s_core_api()
        pod = v1.read_namespaced_pod(name=pod_name, namespace=namespace)
        events = v1.list_namespaced_event(
            namespace=namespace,
            field_selector=f"involvedObject.uid={pod.metadata.uid}"
        )
        return pod, events


    # ---------------------------------
    # PVC Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_pvc')
    def get_pvc(cls, name, namespace):
        """ Returns V1PersistentVolumeClaim object"""
        ret = get_k8s_core_api().read_namespaced_persistent_volume_claim(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_pvc_status')
    def get_pvc_status(cls, name, namespace):
        ret = get_k8s_core_api().read_namespaced_persistent_volume_claim_status(name=name, namespace=namespace)
        return ret

    # ---------------------------------
    # Ingress Methods
    # ---------------------------------

    @classmethod
    @control_plane_sentinel(label='get_ingress')
    def get_ingress(cls, name, namespace):
        ret = get_k8s_networking_api().read_namespaced_ingress(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_ingress_status')
    def get_ingress_status(cls, name, namespace):
        ret = get_k8s_networking_api().read_namespaced_ingress_status(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='get_ingress_list_all')
    def get_ingress_list_all(cls):
        ret = get_k8s_networking_api().list_ingress_for_all_namespaces()
        return ret.items

    # --------------------------------
    # Create Methods
    # --------------------------------

    @classmethod
    @control_plane_sentinel(label='create_from_yaml_objects')
    def create_from_yaml_objects(cls, yaml_objects) -> tuple:

        try:
            result = utils.create_from_yaml(k8s_client=get_k8s_client(),yaml_objects=yaml_objects,verbose=True)
            return result, None

        # except ScannerError as se:
        #     # These errors are yaml format problems
        #     logger.exception(se)
        #     raise se

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error


    @classmethod
    @control_plane_sentinel(label='create_from_file')
    def create_from_file(cls, yaml_file):
        try:
            result = utils.create_from_yaml(get_k8s_client(),yaml_file,verbose=True)
            return result, None

        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error



    @classmethod
    @control_plane_sentinel(label='create_from_directory')
    def create_from_directory(cls, yaml_dir):
        result = utils.create_from_directory(get_k8s_client(), yaml_dir, verbose=True)
        return result


    @classmethod
    @control_plane_sentinel(label='create_node')
    def create_node(cls, body):
        result = get_k8s_core_api().create_node(body=body)
        return result


    @classmethod
    @control_plane_sentinel(label='create_namespace')
    def create_namespace(cls, body):
        result = get_k8s_core_api().create_namespace(body=body)
        return result

    # --------------------------------
    # Delete Methods
    # --------------------------------

    @classmethod
    @control_plane_sentinel(label='delete_service')
    def delete_service(cls, name, namespace):
        result = get_k8s_core_api().delete_namespaced_service(name=name, namespace=namespace)
        return result


    @classmethod
    @control_plane_sentinel(label='delete_job')
    def delete_job(cls, name, namespace):
        result = get_k8s_batch_api().delete_namespaced_job(name=name, namespace=namespace, propagation_policy='Foreground')
        return result

    @classmethod
    @control_plane_sentinel(label='delete_pvc')
    def delete_pvc(cls, name, namespace):
        api = get_k8s_core_api()
        pvc = cls.get_pvc(name=name, namespace=namespace)
        
        logger.debug(f"Initial finalizers: {pvc.metadata.finalizers}")

        if pvc.metadata.finalizers and "kubernetes.io/pvc-protection" in pvc.metadata.finalizers:
            logger.debug("Finalizers found, removing them")

            patch = [{ "op": "remove", "path": "/metadata/finalizers" }]
            api.patch_namespaced_persistent_volume_claim(name, namespace, patch)

            # Retrieve the updated PVC and log its finalizers
            pvc = cls.get_pvc(name=name, namespace=namespace)
            logger.debug(f"Updated finalizers: {pvc.metadata.finalizers}")

        # Proceed with deletion
        result = api.delete_namespaced_persistent_volume_claim(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label="delete_pv")
    def delete_pv(cls, name):
        result = get_k8s_core_api().delete_persistent_volume(name=name)
        return result

    @classmethod
    @control_plane_sentinel(label='delete_namespaced_custom_object')
    def delete_namespaced_custom_object(cls, group, version, name, namespace, crd_plural_name) -> tuple:
        result = get_k8s_custom_object_api().delete_namespaced_custom_object(
            group=group,
            version=version,
            namespace=namespace,
            plural=crd_plural_name,
            name=name
        )
        # Ex of result object:
        # {'kind': 'Status', 'apiVersion': 'v1', 'metadata': {}, 'status': 'Success', 'details': {'name': 'recipe-rayclustervmtest9-raycluster', 'group': 'ray.io', 'kind': 'rayclusters', 'uid': 'dcc79590-a1c9-43b5-a45f-403b32882369'}}
        logger.debug(f"{result=}")
        return result
            

    @classmethod
    @control_plane_sentinel(label='delete_pod')
    def delete_pod(cls, name, namespace):
        result = get_k8s_core_api().delete_namespaced_pod(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label='delete_deployment')
    def delete_deployment(cls, name, namespace):
        result = get_k8s_apps_api().delete_namespaced_deployment(name=name, namespace=namespace)
        return result

    @classmethod
    @control_plane_sentinel(label='delete_ingress')
    def delete_ingress(cls, name, namespace):
        result = get_k8s_networking_api().delete_namespaced_ingress(name=name, namespace=namespace)
        return result
    
    @classmethod
    @control_plane_sentinel(label='delete_namespace')
    def delete_namespace(cls, name):
        result = get_k8s_core_api().delete_namespace(name=name)
        return result

    # --------------------------------
    # Update methods
    # --------------------------------
    @classmethod
    @control_plane_sentinel(label="update_node_label")
    def update_node_labels(cls, node_name, labels: dict):
        client = get_k8s_core_api()
        node = client.read_node(node_name)
        for label, value in labels.items():
            node.metadata.labels[label] = value
        updated_node_data = client.patch_node(name=node_name, body=node)
        return updated_node_data


    # --------------------------------
    # Prometheus methods
    # --------------------------------
    @classmethod
    @control_plane_sentinel(label="add_prometheus_target")
    def add_prometheus_target_to_configmap(cls, name, namespace, target):
        configmap = get_k8s_core_api().read_namespaced_config_map(name=name, namespace=namespace)
        prometheus_string = "prometheus.yml"
        try:
            prometheus_config = yaml.safe_load(configmap.data[prometheus_string])
        except KeyError:
            prometheus_config = yaml.safe_load(configmap.data["prometheus.yaml"])
            prometheus_string = "prometheus.yaml"
        scrape_configs = prometheus_config.get("scrape_configs", [])
        for scrape_config in scrape_configs:
            if "static_configs" in scrape_config:
                for static_config in scrape_config["static_configs"]:
                    if "targets" in static_config:
                        # Add new target if not already present
                        if target not in static_config["targets"]:
                            static_config["targets"].append(target)
                            logger.debug(f"Added target: {target}")
                            break
        configmap.data[prometheus_string] = yaml.dump(prometheus_config)
        result = get_k8s_core_api().replace_namespaced_config_map(name=name, namespace=namespace, body=configmap)
        return result
    
    @classmethod
    @control_plane_sentinel(label="remove_prometheus_target")
    def remove_prometheus_target_from_configmap(cls, name, namespace, target):
        configmap = get_k8s_core_api().read_namespaced_config_map(name=name, namespace=namespace)
        prometheus_string = "prometheus.yml"
        try:
            prometheus_config = yaml.safe_load(configmap.data[prometheus_string])
        except KeyError:
            prometheus_config = yaml.safe_load(configmap.data["prometheus.yaml"])
            prometheus_string = "prometheus.yaml"

        # Remove the target from scrape_configs
        target_removed = False
        scrape_configs = prometheus_config.get("scrape_configs", [])
        logger.debug(f"{scrape_configs=}")
        for scrape_config in scrape_configs:
            if "static_configs" in scrape_config:
                for static_config in scrape_config["static_configs"]:
                    if "targets" in static_config and target in static_config["targets"]:
                        static_config["targets"].remove(target)
                        target_removed = True
                        logger.debug(f"Removed target: {target}")
                        break

        if not target_removed:
            logger.info(f"Target {target} not found in Prometheus config.")
            return None

        configmap.data[prometheus_string] = yaml.dump(prometheus_config)
        result = get_k8s_core_api().replace_namespaced_config_map(name=name, namespace=namespace, body=configmap)
        logger.debug(f"ConfigMap {name} updated successfully.")
        return result

    # ----------------------------------
    # Custom Resource Definition Methods
    # ----------------------------------

    @classmethod
    @control_plane_sentinel(label='create_cluster_custom_object')
    def create_cluster_custom_object(cls, group, version, crd_plural_name, yaml_objects) -> tuple:

        try:
            result = get_k8s_custom_object_api().create_cluster_custom_object(
                group=group,
                version=version,
                plural=crd_plural_name,
                body=yaml_objects
            )
            return result, None
        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error

    @classmethod
    @control_plane_sentinel(label='create_namespaced_custom_object')
    def create_namespaced_custom_object(cls, group, version, namespace, crd_plural_name, yaml_objects) -> tuple:

        try:
            result = get_k8s_custom_object_api().create_namespaced_custom_object(
                group=group,
                version=version,
                namespace=namespace,
                plural=crd_plural_name,
                body=yaml_objects
            )
            return result, None
        except utils.FailToCreateError as e:
            logger.warning(e)
            error = e.api_exceptions
            return None, error

    @classmethod
    @control_plane_sentinel(label='list_namespaced_custom_object')
    def list_namespaced_custom_object(cls, group, version, namespace, crd_plural_name):
        """
        List all custom objects of a specific type in a namespace.
        Returns list of custom objects.
        """
        ret = get_k8s_custom_object_api().list_namespaced_custom_object(
            group=group,
            version=version,
            namespace=namespace,
            plural=crd_plural_name
        )
        return ret.get('items', [])

    @classmethod
    @control_plane_sentinel(label='get_namespaced_scoped_custom_object_status')
    def get_namespaced_scoped_custom_object_status(cls, name, namespace, group, version, crd_plural_name):
        ret = get_k8s_custom_object_api().get_namespaced_custom_object_status(
            group=group,
            version=version,
            namespace=namespace,
            plural=crd_plural_name,
            name=name
        )
        return ret
    
    @classmethod
    @control_plane_sentinel(label='get_cluster_scoped_custom_object_status')
    def get_cluster_scoped_custom_object_status(cls, name, group, version, crd_plural_name):
        ret = get_k8s_custom_object_api().get_cluster_custom_object_status(
            group=group,
            version=version,
            plural=crd_plural_name,
            name=name
        )
        return ret
    

    @classmethod
    @control_plane_sentinel(label='get_cluster_custom_object')
    def get_cluster_scoped_custom_object(cls, group, version, name, crd_plural_name):
        ret = get_k8s_custom_object_api().get_cluster_custom_object(
            group=group,
            version=version,
            plural=crd_plural_name,
            name=name
        )
        return ret
    

    @classmethod
    @control_plane_sentinel(label='get_namespaced_custom_object')
    def get_namespaced_scoped_custom_object(cls, group, version, namespace, name, crd_plural_name):
        ret = get_k8s_custom_object_api().get_namespaced_custom_object(
            group=group,
            version=version,
            namespace=namespace,
            plural=crd_plural_name,
            name=name
        )
        return ret
    

    @classmethod
    @control_plane_sentinel(label='delete_cluster_custom_object')
    def delete_cluster_custom_object(cls, group, version, name, crd_plural_name) -> tuple:
        result = get_k8s_custom_object_api().delete_cluster_custom_object(
            group=group,
            version=version,
            plural=crd_plural_name,
            name=name
        )
        # Example of result object:
        # {'kind': 'Status', 'apiVersion': 'v1', 'metadata': {}, 'status': 'Success', 'details': {'name': 'team-b-cohort', 'group': 'kueue.x-k8s.io', 'kind': 'cohorts', 'uid': '12345678-abcd-1234-efgh-1234567890ab'}}
        logger.debug(f"{result=}")
        return result
    

    # --------------------------------
    # Team 
    # --------------------------------

    @classmethod
    @control_plane_sentinel(label='get_priority_class')
    def get_priority_class(cls, name) -> V1PriorityClass:
        ret = get_k8s_scheduling_api().list_priority_class()
        list = ret.items
        for item in list:
            if item.metadata.name == name:
                return item
        return None

    # ----------------------------------
    # Secret Methods
    # ----------------------------------

    @classmethod
    @control_plane_sentinel(label='list_secrets')
    def list_secrets(cls, namespace):
        """
        List all secrets in the specified namespace.
        Returns list of secret objects.
        """
        ret = get_k8s_core_api().list_namespaced_secret(namespace=namespace)
        return ret.items

    @classmethod
    @control_plane_sentinel(label='get_secret')
    def get_secret(cls, name, namespace):
        """
        Get a specific secret by name and namespace.
        Returns secret object.
        """
        ret = get_k8s_core_api().read_namespaced_secret(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='create_secret')
    def create_secret(cls, secret_body, namespace):
        """
        Create a secret in the specified namespace.
        Returns created secret object.
        """
        ret = get_k8s_core_api().create_namespaced_secret(namespace=namespace, body=secret_body)
        return ret

    @classmethod
    @control_plane_sentinel(label='update_secret')
    def update_secret(cls, name, namespace, secret_body):
        """
        Update a secret in the specified namespace.
        Returns updated secret object.
        """
        ret = get_k8s_core_api().replace_namespaced_secret(name=name, namespace=namespace, body=secret_body)
        return ret

    @classmethod
    @control_plane_sentinel(label='delete_secret')
    def delete_secret(cls, name, namespace):
        """
        Delete a secret in the specified namespace.
        Returns status object.
        """
        ret = get_k8s_core_api().delete_namespaced_secret(name=name, namespace=namespace)
        return ret

    @classmethod
    @control_plane_sentinel(label='delete_configmap')
    def delete_configmap(cls, name, namespace):
        """
        Delete a ConfigMap in the specified namespace.
        Returns status object.
        """
        ret = get_k8s_core_api().delete_namespaced_config_map(name=name, namespace=namespace)
        return ret