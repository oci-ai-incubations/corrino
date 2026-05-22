# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit + ViewSet tests for `api.drf.pod_logs`."""

import datetime
import logging
import unittest
from unittest.mock import Mock, patch

import kubernetes
from django.contrib.auth.models import User
from django.test import TestCase
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from api.drf.pod_logs import (
    PodLogsViewSet,
    process_k8s_exceptions,
)

logger = logging.getLogger("test")


# ----------------------------------------------------------------------------
# process_k8s_exceptions (pure helper — unittest-only)
# ----------------------------------------------------------------------------


class ProcessK8sExceptionsTests(unittest.TestCase):
    def test_no_exceptions_returns_none(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        result = {"success": True}
        exceptions = {"not_found": False, "pod_exceptions": [], "general_exceptions": []}
        data, http_status = process_k8s_exceptions(result, exceptions)
        self.assertIsNone(data)
        self.assertIsNone(http_status)

    def test_not_found_returns_404(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        result = {"success": False}
        exceptions = {"not_found": True, "pod_exceptions": [], "general_exceptions": []}
        data, http_status = process_k8s_exceptions(result, exceptions)
        self.assertEqual(http_status, status.HTTP_404_NOT_FOUND)
        self.assertIn("error", data)

    def test_pod_exceptions_returns_500(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        result = {"success": False}
        exceptions = {
            "not_found": False,
            "pod_exceptions": [{"pod": "p", "namespace": "ns", "status_code": 500}],
            "general_exceptions": [],
        }
        data, http_status = process_k8s_exceptions(result, exceptions)
        self.assertEqual(http_status, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_general_exceptions_returns_500(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        result = {"success": False}
        exceptions = {"not_found": False, "pod_exceptions": [], "general_exceptions": [{}]}
        data, http_status = process_k8s_exceptions(result, exceptions)
        self.assertEqual(http_status, status.HTTP_500_INTERNAL_SERVER_ERROR)

    def test_unknown_failure_returns_500(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        result = {"success": False}
        exceptions = {"not_found": False, "pod_exceptions": [], "general_exceptions": []}
        data, http_status = process_k8s_exceptions(result, exceptions)
        self.assertEqual(http_status, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertIn("error", data)

    def test_container_exceptions_with_success_returns_200_with_warning(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        result = {"success": True}
        exceptions = {"container_exceptions": [{"container": "c1", "pod": "p1"}]}
        data, http_status = process_k8s_exceptions(result, exceptions)
        self.assertEqual(http_status, status.HTTP_200_OK)
        self.assertIn("warning", data)

    def test_custom_messages_used(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        result = {"success": False}
        exceptions = {"not_found": True, "pod_exceptions": [], "general_exceptions": []}
        data, _ = process_k8s_exceptions(result, exceptions, custom_messages={"not_found": "Custom not found"})
        self.assertEqual(data["error"], "Custom not found")


# ----------------------------------------------------------------------------
# PodLogsViewSet._clean_log_line (pure helper)
# ----------------------------------------------------------------------------


class CleanLogLineTests(unittest.TestCase):
    def test_strips_ansi_codes(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vs = PodLogsViewSet()
        line = "\x1b[31mERROR\x1b[0m: failure"
        self.assertEqual(vs._clean_log_line(line), "ERROR: failure")

    def test_removes_ray_repetition(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vs = PodLogsViewSet()
        line = "some message [repeated 5x across cluster]"
        self.assertEqual(vs._clean_log_line(line), "some message")

    def test_replaces_tabs(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        vs = PodLogsViewSet()
        self.assertEqual(vs._clean_log_line("a\tb"), "a b")


# ----------------------------------------------------------------------------
# ViewSet integration via DRF test client (DB-touching → django TestCase)
# ----------------------------------------------------------------------------


class _AuthenticatedAPITestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser("pod_logs_user", "pl@example.com", "pw12345")
        cls.token = Token.objects.create(user=cls.user)

    def setUp(self):
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")


def _api_exception(status_code: int, reason: str = "boom"):
    """Build a kubernetes.client ApiException with a status code."""
    exc = kubernetes.client.exceptions.ApiException(status=status_code, reason=reason)
    return exc


class PodLogsViewSetTests(_AuthenticatedAPITestCase):
    @patch("api.drf.pod_logs.KubernetesDao.get_pod_log")
    @patch("api.drf.pod_logs.KubernetesDao.get_pod")
    def test_retrieve_happy_path(self, mock_get_pod, mock_log):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c1 = Mock()
        c1.name = "c1"
        pod = Mock()
        pod.spec.containers = [c1]
        mock_get_pod.return_value = pod
        mock_log.return_value = "line1\nline2"
        resp = self.client.get("/pod_logs/default/p1/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("containers", resp.data)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_log")
    @patch("api.drf.pod_logs.KubernetesDao.get_pod")
    def test_retrieve_filtered_container(self, mock_get_pod, mock_log):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c1 = Mock()
        c1.name = "c1"
        c2 = Mock()
        c2.name = "c2"
        pod = Mock()
        pod.spec.containers = [c1, c2]
        mock_get_pod.return_value = pod
        mock_log.return_value = "log"
        resp = self.client.get("/pod_logs/default/p1/?container=c1")
        self.assertEqual(resp.status_code, 200)
        # Only one container call
        self.assertEqual(mock_log.call_count, 1)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_log")
    @patch("api.drf.pod_logs.KubernetesDao.get_pod")
    def test_retrieve_container_log_exception_warning(self, mock_get_pod, mock_log):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        c1 = Mock()
        c1.name = "c1"
        pod = Mock()
        pod.spec.containers = [c1]
        mock_get_pod.return_value = pod
        mock_log.side_effect = RuntimeError("log read failed")
        resp = self.client.get("/pod_logs/default/p1/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("warning", resp.data)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod")
    def test_retrieve_pod_not_found(self, mock_get_pod):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get_pod.side_effect = _api_exception(404, "Not Found")
        resp = self.client.get("/pod_logs/default/p1/")
        self.assertEqual(resp.status_code, 404)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod")
    def test_retrieve_pod_other_api_exception(self, mock_get_pod):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get_pod.side_effect = _api_exception(500, "Server Error")
        resp = self.client.get("/pod_logs/default/p1/")
        self.assertEqual(resp.status_code, 500)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod")
    def test_retrieve_pod_generic_exception(self, mock_get_pod):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get_pod.side_effect = RuntimeError("unexpected")
        resp = self.client.get("/pod_logs/default/p1/")
        self.assertEqual(resp.status_code, 500)


class PodLogsDeploymentUUIDTests(_AuthenticatedAPITestCase):
    @patch("api.drf.pod_logs.KubernetesDao.get_pod_list_by_label_selector")
    @patch("api.drf.pod_logs.KubernetesDao.list_namespaces")
    def test_happy_path(self, mock_ns, mock_pods):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ns = Mock()
        ns.metadata.name = "default"
        mock_ns.return_value = [ns]
        pod = Mock()
        pod.metadata.name = "p1"
        pod.status.phase = "Running"
        mock_pods.return_value = [pod]
        resp = self.client.get("/pod_logs/uuid-123/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["pods"]), 1)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_list_by_label_selector")
    @patch("api.drf.pod_logs.KubernetesDao.list_namespaces")
    def test_swallows_per_namespace_exceptions(self, mock_ns, mock_pods):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ns1 = Mock()
        ns1.metadata.name = "ns1"
        ns2 = Mock()
        ns2.metadata.name = "ns2"
        mock_ns.return_value = [ns1, ns2]
        # First namespace raises, second returns a pod
        pod = Mock()
        pod.metadata.name = "p1"
        pod.status.phase = "Running"
        mock_pods.side_effect = [RuntimeError("permission"), [pod]]
        resp = self.client.get("/pod_logs/uuid-123/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["pods"]), 1)


class PodsByNamespaceViewSetTests(_AuthenticatedAPITestCase):
    @patch("api.drf.pod_logs.KubernetesDao.get_pod_list_namespaced")
    @patch("api.drf.pod_logs.KubernetesDao.list_namespaces")
    def test_list_happy_path(self, mock_ns, mock_pods):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ns = Mock()
        ns.metadata.name = "default"
        mock_ns.return_value = [ns]
        pod = Mock()
        pod.metadata.name = "p1"
        pod.metadata.creation_timestamp = datetime.datetime(2025, 8, 5, 22, 23, 12)
        pod.status.phase = "Running"
        mock_pods.return_value = [pod]
        resp = self.client.get("/pods_by_namespace/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("default", resp.data)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_list_namespaced")
    @patch("api.drf.pod_logs.KubernetesDao.list_namespaces")
    def test_list_with_null_creation_timestamp(self, mock_ns, mock_pods):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ns = Mock()
        ns.metadata.name = "default"
        mock_ns.return_value = [ns]
        pod = Mock()
        pod.metadata.name = "p1"
        pod.metadata.creation_timestamp = None
        pod.status.phase = "Pending"
        mock_pods.return_value = [pod]
        resp = self.client.get("/pods_by_namespace/")
        self.assertEqual(resp.status_code, 200)


class PodEventsViewSetTests(_AuthenticatedAPITestCase):
    @patch("api.drf.pod_logs.KubernetesDao.get_pod_events")
    def test_happy_path(self, mock_events):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        event = Mock()
        event.type = "Normal"
        event.reason = "Started"
        event.message = "Pod started"
        event.count = 1
        event.first_timestamp = datetime.datetime(2025, 8, 5, 22, 23)
        event.last_timestamp = datetime.datetime(2025, 8, 5, 22, 25)
        event.source.component = "kubelet"
        mock_events.return_value = Mock(items=[event])
        resp = self.client.get("/pod_events/default/p1/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data["events"]), 1)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_events")
    def test_events_with_null_timestamps_and_no_source(self, mock_events):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        event = Mock()
        event.type = "Warning"
        event.reason = "BackOff"
        event.message = "Backing off"
        event.count = 3
        event.first_timestamp = None
        event.last_timestamp = None
        event.source = None
        mock_events.return_value = Mock(items=[event])
        resp = self.client.get("/pod_events/default/p1/")
        self.assertEqual(resp.status_code, 200)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_events")
    def test_pod_not_found(self, mock_events):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_events.side_effect = _api_exception(404, "Not Found")
        resp = self.client.get("/pod_events/default/p1/")
        self.assertEqual(resp.status_code, 404)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_events")
    def test_other_api_exception(self, mock_events):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_events.side_effect = _api_exception(500, "Error")
        resp = self.client.get("/pod_events/default/p1/")
        self.assertEqual(resp.status_code, 500)

    @patch("api.drf.pod_logs.KubernetesDao.get_pod_events")
    def test_generic_exception(self, mock_events):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_events.side_effect = RuntimeError("unexpected")
        resp = self.client.get("/pod_events/default/p1/")
        self.assertEqual(resp.status_code, 500)


class DescribePodViewSetTests(_AuthenticatedAPITestCase):
    def _build_pod_and_events(self, with_container_states=True):
        """Build a fully-populated pod + events Mock."""
        pod = Mock()
        pod.metadata.name = "p1"
        pod.metadata.namespace = "default"
        pod.metadata.uid = "uid1"
        pod.metadata.labels = {"app": "x"}
        pod.metadata.annotations = {"k": "v"}
        pod.metadata.creation_timestamp = datetime.datetime(2025, 8, 5, 22, 23)
        owner = Mock()
        owner.kind = "ReplicaSet"
        owner.name = "rs1"
        pod.metadata.owner_references = [owner]

        pod.spec.node_name = "node-1"
        pod.spec.priority = 0
        pod.spec.service_account_name = "default"
        pod.spec.node_selector = {"sel": "v"}
        tol = Mock()
        tol.key = "k"
        tol.operator = "Exists"
        tol.effect = "NoExecute"
        tol.toleration_seconds = 300
        pod.spec.tolerations = [tol]
        vol = Mock()
        vol.name = "v1"
        vol.to_dict.return_value = {"name": "v1", "host_path": {}}
        pod.spec.volumes = [vol]

        container = Mock()
        container.name = "c1"
        container.image = "img:latest"
        container.image_pull_policy = "Always"
        container.command = []
        container.args = []
        port = Mock()
        port.container_port = 8080
        port.protocol = "TCP"
        port.name = "http"
        container.ports = [port]
        env = Mock()
        env.name = "K"
        env.value = "V"
        env.value_from = None
        container.env = [env]
        ef = Mock()
        ef.config_map_ref = None
        ef.secret_ref = None
        container.env_from = [ef]
        container.resources = None
        vm = Mock()
        vm.name = "v1"
        vm.mount_path = "/m"
        vm.read_only = True
        container.volume_mounts = [vm]
        container.liveness_probe = None
        container.readiness_probe = None
        pod.spec.containers = [container]

        pod.status.phase = "Running"
        pod.status.pod_ip = "10.0.0.1"
        pod.status.pod_ips = []
        pod.status.start_time = datetime.datetime(2025, 8, 5, 22, 24)
        pod.status.qos_class = "BestEffort"
        cond = Mock()
        cond.type = "Ready"
        cond.status = "True"
        cond.last_transition_time = datetime.datetime(2025, 8, 5, 22, 25)
        cond.reason = None
        cond.message = None
        pod.status.conditions = [cond]
        if with_container_states:
            running_state = Mock()
            running_state.started_at = datetime.datetime(2025, 8, 5, 22, 25)
            state = Mock()
            state.running = running_state
            state.waiting = None
            state.terminated = None
            cs = Mock()
            cs.name = "c1"
            cs.ready = True
            cs.restart_count = 0
            cs.container_id = "cid"
            cs.image = "img:latest"
            cs.image_id = "iid"
            cs.state = state
            pod.status.container_statuses = [cs]
        else:
            pod.status.container_statuses = []

        ev = Mock()
        ev.type = "Normal"
        ev.reason = "Started"
        ev.message = "ok"
        ev.count = 1
        ev.first_timestamp = datetime.datetime(2025, 8, 5, 22, 23)
        ev.last_timestamp = datetime.datetime(2025, 8, 5, 22, 23)
        ev.source.component = "kubelet"
        events = Mock(items=[ev])
        return pod, events

    @patch("api.drf.pod_logs.KubernetesDao.describe_pod")
    def test_happy_path_running(self, mock_desc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_desc.return_value = self._build_pod_and_events()
        resp = self.client.get("/describe_pod/default/p1/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["metadata"]["name"], "p1")
        self.assertEqual(len(resp.data["containers"]), 1)
        self.assertEqual(len(resp.data["container_statuses"]), 1)

    @patch("api.drf.pod_logs.KubernetesDao.describe_pod")
    def test_waiting_container_state(self, mock_desc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pod, events = self._build_pod_and_events()
        # Force waiting state instead of running
        waiting = Mock()
        waiting.reason = "ImagePullBackOff"
        waiting.message = "cannot pull"
        new_state = Mock()
        new_state.running = None
        new_state.waiting = waiting
        new_state.terminated = None
        pod.status.container_statuses[0].state = new_state
        mock_desc.return_value = (pod, events)
        resp = self.client.get("/describe_pod/default/p1/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["container_statuses"][0]["state"]["state"], "waiting")

    @patch("api.drf.pod_logs.KubernetesDao.describe_pod")
    def test_terminated_container_state(self, mock_desc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pod, events = self._build_pod_and_events()
        terminated = Mock()
        terminated.exit_code = 137
        terminated.reason = "OOMKilled"
        terminated.message = "out of memory"
        terminated.started_at = datetime.datetime(2025, 8, 5, 22, 24)
        terminated.finished_at = datetime.datetime(2025, 8, 5, 22, 25)
        new_state = Mock()
        new_state.running = None
        new_state.waiting = None
        new_state.terminated = terminated
        pod.status.container_statuses[0].state = new_state
        mock_desc.return_value = (pod, events)
        resp = self.client.get("/describe_pod/default/p1/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["container_statuses"][0]["state"]["state"], "terminated")

    @patch("api.drf.pod_logs.KubernetesDao.describe_pod")
    def test_pod_not_found(self, mock_desc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_desc.side_effect = _api_exception(404, "Not Found")
        resp = self.client.get("/describe_pod/default/p1/")
        self.assertEqual(resp.status_code, 404)

    @patch("api.drf.pod_logs.KubernetesDao.describe_pod")
    def test_other_api_exception(self, mock_desc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_desc.side_effect = _api_exception(500, "Server Error")
        resp = self.client.get("/describe_pod/default/p1/")
        self.assertEqual(resp.status_code, 500)

    @patch("api.drf.pod_logs.KubernetesDao.describe_pod")
    def test_generic_exception(self, mock_desc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_desc.side_effect = RuntimeError("boom")
        resp = self.client.get("/describe_pod/default/p1/")
        self.assertEqual(resp.status_code, 500)


# ----------------------------------------------------------------------------
# Serializers (cover the no-op create/update overrides)
# ----------------------------------------------------------------------------


class SerializerNoOpTests(unittest.TestCase):
    def test_serializers_no_op_methods(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.drf.pod_logs import (
            DescribePodSerializer,
            PodEventsSerializer,
            PodLogsContainerSerializer,
            PodLogsNamespaceSerializer,
            PodLogsUUIDSerializer,
            PodsNameSerializer,
            PodsNameSpaceSerializer,
        )

        for cls in (
            DescribePodSerializer,
            PodEventsSerializer,
            PodLogsContainerSerializer,
            PodLogsNamespaceSerializer,
            PodLogsUUIDSerializer,
            PodsNameSerializer,
            PodsNameSpaceSerializer,
        ):
            inst = cls()
            self.assertIsNone(inst.create({}))
            self.assertIsNone(inst.update(None, {}))

    def test_pods_namespace_serializer_internal_value_validation(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework import serializers

        from api.drf.pod_logs import PodsNameSpaceSerializer

        s = PodsNameSpaceSerializer()
        with self.assertRaises(serializers.ValidationError):
            s.to_internal_value({"namespace1": "not-a-list"})
