# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
from unittest.mock import MagicMock, Mock, patch

from django.contrib.auth.models import User
from django.test import TestCase
from kubernetes.client.exceptions import ApiException
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from api.control_plane.digest import Digest
from api.exceptions import RecipeSchemaValidationError
from api.models.deployment import Deployment

logger = logging.getLogger("test")


class DeploymentModelTest(TestCase):
    """
    See https://docs.djangoproject.com/en/4.1/topics/db/queries/#querying-jsonfield
    """

    def test_deployment_filter_queries(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        cmd = Digest()
        cmd.add_data("a", True)
        cmd.add_data("b", {"whatever": 30, "what": False})
        cmd.add_data("c", "ok")
        cmd.add_data("user_id", 5000)
        cmd.add_data("owner", "Bob")
        Deployment.create_entry(cmd, "8w0e9r8w9er8we")

        cmd.add_data("a", False)
        cmd.add_data("b", {"whatever": 30000, "goober": True})
        cmd.add_data("c", "not ok")
        cmd.add_data("d", 1)
        cmd.add_data("user_id", 5001)
        cmd.add_data("owner", "Bob")
        Deployment.create_entry(cmd, "owerioweiroweir")

        # (2 matches)
        results = Deployment.objects.all()
        self.assertTrue(len(results) == 2)
        for worker in results:
            cmd = worker.get_cmd()
            self.assertIsInstance(cmd, Digest)

        # Boolean value
        results = Deployment.objects.filter(command__data__a=True)
        self.assertTrue(len(results) == 1)

        # nested
        results = Deployment.objects.filter(command__data__b__whatever=30)
        self.assertTrue(len(results) == 1)

        # String value
        results = Deployment.objects.filter(command__data__c="ok")
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute is present and has value
        results = Deployment.objects.filter(command__data__d=1)
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute is present
        results = Deployment.objects.filter(command__data__d__isnull=False)
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute not present
        results = Deployment.objects.filter(command__data__d__isnull=True)
        self.assertTrue(len(results) == 1)

        # specific integer
        results = Deployment.objects.filter(command__data__user_id=5000)
        self.assertTrue(len(results) == 1)

        # match multiple (2 matches)
        results = Deployment.objects.filter(command__data__owner="Bob")
        self.assertTrue(len(results) == 2)

        # specific dict
        results = Deployment.objects.filter(command__data__b={"whatever": 30000, "goober": True})
        self.assertTrue(len(results) == 1)

        # variables
        whatever_value = 30000
        goober_value = True
        results = Deployment.objects.filter(command__data__b={"whatever": whatever_value, "goober": goober_value})
        self.assertTrue(len(results) == 1)

        # top dict contains (2 matches)
        results = Deployment.objects.filter(command__data__contains={"owner": "Bob"})
        self.assertTrue(len(results) == 2)

        # nested dict contains
        results = Deployment.objects.filter(command__data__b__contains={"goober": True})
        self.assertTrue(len(results) == 1)

        # nested dict contains multiple key/value pairs
        results = Deployment.objects.filter(command__data__b__contains={"goober": True, "whatever": 30000})
        self.assertTrue(len(results) == 1)

        # ignore case anywhere
        results = Deployment.objects.filter(command__data__icontains="GOOBER")
        self.assertTrue(len(results) == 1)

        # has keys (2 matches)
        results = Deployment.objects.filter(command__data__has_keys=["owner", "user_id"])
        self.assertTrue(len(results) == 2)

        # has any keys
        results = Deployment.objects.filter(command__data__has_any_keys=["nope", "d"])
        self.assertTrue(len(results) == 1)

    def test_get_entry_by_uuid(self):
        """
        Test retrieving deployments by UUID
        """
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        # Create test deployments with specific UUIDs
        test_uuid1 = "test-uuid-12345"
        test_uuid2 = "test-uuid-67890"
        non_existent_uuid = "non-existent-uuid"

        # Create first deployment
        cmd1 = Digest()
        cmd1.add_data("name", "Test Deployment 1")
        cmd1.add_data("version", 1)
        Deployment.create_entry(cmd1, test_uuid1)

        # Create second deployment
        cmd2 = Digest()
        cmd2.add_data("name", "Test Deployment 2")
        cmd2.add_data("version", 2)
        Deployment.create_entry(cmd2, test_uuid2)

        # Test retrieving by valid UUID
        deployment1 = Deployment.get_entry_by_uuid(test_uuid1)
        self.assertIsNotNone(deployment1)
        self.assertEqual(deployment1.uuid, test_uuid1)

        # Verify the data in the retrieved deployment
        cmd_data = deployment1.get_cmd()
        self.assertEqual(cmd_data.get_data("name"), "Test Deployment 1")
        self.assertEqual(cmd_data.get_data("version"), 1)

        # Test retrieving by second valid UUID
        deployment2 = Deployment.get_entry_by_uuid(test_uuid2)
        self.assertIsNotNone(deployment2)
        self.assertEqual(deployment2.uuid, test_uuid2)

        # Test retrieving by non-existent UUID should return None
        deployment_none = Deployment.get_entry_by_uuid(non_existent_uuid)
        self.assertIsNone(deployment_none)


class CanonicalNameTest(TestCase):
    """ """

    def test_name_with_dashes(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        #  this matrix is a list of tuples where
        #       first element is the user-provided deployment name
        #       second element is the canonical deployment name

        test_deployment_name_matrix = [
            ("with_underscores", "with-underscores"),
            ("with spaces", "with-spaces"),
            ("this-is-as-is", "this-is-as-is"),
            ("GPU-TEST-123 A", "gpu-test-123-a"),
            ("Vishnu's GPU-TeSt", "vishnu-s-gpu-test"),
            ("1234567890 1234567890-1234567890&1234567890", "1234567890-1234567890-1234567890"),  # test truncation
        ]

        for original, expected in test_deployment_name_matrix:
            canonical = Digest.get_canonical_form(original)
            # logger.info(f'{original} / {canonical} / {expected}')
            self.assertEqual(canonical, expected)


# ----------------------------------------------------------------------------------------
# DRF ViewSet authenticated test helper
# ----------------------------------------------------------------------------------------


class _AuthenticatedAPITestCase(TestCase):
    """Provides an APIClient authenticated as a superuser via TokenAuthentication."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_superuser("coverage_user", "cov@example.com", "pw12345")
        cls.token = Token.objects.create(user=cls.user)

    def setUp(self):
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")


# ----------------------------------------------------------------------------------------
# RecipeView / RecipeViewSet (api/drf/recipes.py)
# ----------------------------------------------------------------------------------------


class RecipeViewTests(_AuthenticatedAPITestCase):
    def test_get_returns_example(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from api.drf.recipes import RecipeView

        view = RecipeView.as_view()
        from rest_framework.test import APIRequestFactory, force_authenticate

        factory = APIRequestFactory()
        request = factory.get("/recipe-view/")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        self.assertIn("submission", response.data)

    def test_post_valid_submission(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.recipes import RecipeView

        view = RecipeView.as_view()
        factory = APIRequestFactory()
        request = factory.post("/recipe-view/", {"submission": {"hello": "world"}}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 201)

    def test_post_invalid_submission(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.recipes import RecipeView

        view = RecipeView.as_view()
        factory = APIRequestFactory()
        # send something that's not valid JSON for the JSONField
        request = factory.post("/recipe-view/", {}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 400)


class RecipeViewSetTests(_AuthenticatedAPITestCase):
    def test_list_returns_examples(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.recipes import RecipeViewSet

        view = RecipeViewSet.as_view({"get": "list"})
        factory = APIRequestFactory()
        request = factory.get("/recipes/")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(len(response.data) > 0)

    def test_create_valid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.recipes import RecipeViewSet

        view = RecipeViewSet.as_view({"post": "create"})
        factory = APIRequestFactory()
        request = factory.post("/recipes/", {"submission": {"a": 1}}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 201)

    def test_create_invalid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.recipes import RecipeViewSet

        view = RecipeViewSet.as_view({"post": "create"})
        factory = APIRequestFactory()
        request = factory.post("/recipes/", {}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 400)


# ----------------------------------------------------------------------------------------
# NotImplementedView / NotImplementedViewSet (api/drf/scaffold.py)
# ----------------------------------------------------------------------------------------


class NotImplementedViewTests(_AuthenticatedAPITestCase):
    def test_get_returns_message(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.scaffold import NotImplementedView

        view = NotImplementedView.as_view()
        factory = APIRequestFactory()
        request = factory.get("/scaffold/")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data.get("message"), "not implemented")

    def test_post_valid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.scaffold import NotImplementedView

        view = NotImplementedView.as_view()
        factory = APIRequestFactory()
        request = factory.post("/scaffold/", {"message": "ok"}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 201)

    def test_post_invalid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.scaffold import NotImplementedView

        view = NotImplementedView.as_view()
        factory = APIRequestFactory()
        request = factory.post("/scaffold/", {}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 400)


class NotImplementedViewSetTests(_AuthenticatedAPITestCase):
    def test_list(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.scaffold import NotImplementedViewSet

        view = NotImplementedViewSet.as_view({"get": "list"})
        factory = APIRequestFactory()
        request = factory.get("/ni/")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 200)

    def test_create_valid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.scaffold import NotImplementedViewSet

        view = NotImplementedViewSet.as_view({"post": "create"})
        factory = APIRequestFactory()
        request = factory.post("/ni/", {"message": "hello"}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 201)

    def test_create_invalid(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        from rest_framework.test import APIRequestFactory, force_authenticate

        from api.drf.scaffold import NotImplementedViewSet

        view = NotImplementedViewSet.as_view({"post": "create"})
        factory = APIRequestFactory()
        request = factory.post("/ni/", {}, format="json")
        force_authenticate(request, user=self.user)
        response = view(request)
        self.assertEqual(response.status_code, 400)


# ----------------------------------------------------------------------------------------
# UndeployViewSet (api/drf/undeploy.py)
# ----------------------------------------------------------------------------------------


class UndeployViewSetTests(_AuthenticatedAPITestCase):
    def test_undeploy_requires_one_of(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.post("/undeploy/", {}, format="json")
        self.assertEqual(resp.status_code, 400)

    @patch("api.drf.undeploy.ControlPlaneManager.decommission_deployment")
    def test_undeploy_cannot_provide_both_falls_through_to_uuid_path(self, mock_decom):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # When both are provided the new serializer fails, but the fallback UuidSerializer
        # succeeds (it only requires deployment_uuid), so the request still routes to
        # decommission_deployment via the legacy path.
        resp = self.client.post(
            "/undeploy/", {"deployment_uuid": "uuid-1", "deployment_group_id": "g-1"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        mock_decom.assert_called_once_with(uuid="uuid-1")

    @patch("api.drf.undeploy.ControlPlaneManager.decommission_deployment")
    def test_undeploy_with_uuid_success(self, mock_decom):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.post("/undeploy/", {"deployment_uuid": "uuid-1"}, format="json")
        self.assertEqual(resp.status_code, 200)
        mock_decom.assert_called_once_with(uuid="uuid-1")

    @patch("api.drf.undeploy.ControlPlaneManager.decommission_deployment", side_effect=Deployment.DoesNotExist())
    def test_undeploy_with_uuid_not_found(self, mock_decom):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.post("/undeploy/", {"deployment_uuid": "missing"}, format="json")
        self.assertEqual(resp.status_code, 404)

    @patch("api.drf.undeploy.ControlPlaneManager.decommission_deployment", side_effect=RuntimeError("boom"))
    def test_undeploy_with_uuid_internal_error(self, mock_decom):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.post("/undeploy/", {"deployment_uuid": "x"}, format="json")
        self.assertEqual(resp.status_code, 500)

    def test_undeploy_group_not_found(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # no deployments exist for this group
        resp = self.client.post("/undeploy/", {"deployment_group_id": "no-such-group"}, format="json")
        self.assertEqual(resp.status_code, 404)

    @patch("api.drf.undeploy.ControlPlaneManager.decommission_deployment")
    def test_undeploy_group_success(self, mock_decom):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # create a deployment that's part of group "g1"
        cmd = Digest()
        cmd.add_data("deployment_group_id", "g1")
        Deployment.create_entry(cmd, "uuid-g1-1")

        resp = self.client.post("/undeploy/", {"deployment_group_id": "g1"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["undeployed_count"], 1)
        self.assertEqual(resp.data["deployment_group_id"], "g1")
        mock_decom.assert_called_once()

    @patch("api.drf.undeploy.ControlPlaneManager.decommission_deployment", side_effect=RuntimeError("oops"))
    def test_undeploy_group_partial_failure(self, mock_decom):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Digest()
        cmd.add_data("deployment_group_id", "g2")
        Deployment.create_entry(cmd, "uuid-g2-1")

        resp = self.client.post("/undeploy/", {"deployment_group_id": "g2"}, format="json")
        self.assertEqual(resp.status_code, 207)
        self.assertEqual(resp.data["failed_count"], 1)
        self.assertIn("failed_deployments", resp.data)


# ----------------------------------------------------------------------------------------
# SecretsViewSet (api/drf/secrets.py)
# ----------------------------------------------------------------------------------------


def _make_k8s_secret(name="s1", namespace="default", secret_type="Opaque", data=None):  # noqa: S107 — k8s secret type, not a credential
    """Helper that mimics a kubernetes.client.V1Secret response."""
    secret = MagicMock()
    secret.metadata.name = name
    secret.metadata.namespace = namespace
    secret.metadata.creation_timestamp = None
    secret.type = secret_type
    secret.data = data or {"k": "djAK"}
    return secret


class SecretsViewSetTests(_AuthenticatedAPITestCase):
    @patch("api.drf.secrets.KubernetesDao.list_secrets")
    def test_list_secrets_default_namespace(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_list.return_value = [_make_k8s_secret(name="a"), _make_k8s_secret(name="b", data=None)]
        resp = self.client.get("/secrets/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 2)
        mock_list.assert_called_once_with(namespace="default")

    @patch("api.drf.secrets.KubernetesDao.list_secrets")
    def test_list_secrets_custom_namespace(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_list.return_value = []
        resp = self.client.get("/secrets/?namespace=team-a")
        self.assertEqual(resp.status_code, 200)
        mock_list.assert_called_once_with(namespace="team-a")

    @patch("api.drf.secrets.KubernetesDao.list_secrets", side_effect=RuntimeError("boom"))
    def test_list_secrets_internal_error(self, mock_list):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/secrets/")
        self.assertEqual(resp.status_code, 500)

    @patch("api.drf.secrets.KubernetesDao.get_secret")
    def test_retrieve_secret_with_namespace_in_pk(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = _make_k8s_secret(name="alpha", namespace="ns1")
        resp = self.client.get("/secrets/ns1:alpha/")
        self.assertEqual(resp.status_code, 200)
        mock_get.assert_called_once_with(name="alpha", namespace="ns1")

    @patch("api.drf.secrets.KubernetesDao.get_secret")
    def test_retrieve_secret_bare_name(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        mock_get.return_value = _make_k8s_secret(name="solo")
        resp = self.client.get("/secrets/solo/")
        self.assertEqual(resp.status_code, 200)
        mock_get.assert_called_once_with(name="solo", namespace="default")

    @patch("api.drf.secrets.KubernetesDao.get_secret")
    def test_retrieve_secret_not_found(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        api_exc = ApiException(status=404, reason="Not Found")
        mock_get.side_effect = api_exc
        resp = self.client.get("/secrets/missing/")
        self.assertEqual(resp.status_code, 404)

    @patch("api.drf.secrets.KubernetesDao.get_secret")
    def test_retrieve_secret_api_error_500(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        api_exc = ApiException(status=500, reason="Server")
        mock_get.side_effect = api_exc
        resp = self.client.get("/secrets/boom/")
        self.assertEqual(resp.status_code, 500)

    @patch("api.drf.secrets.KubernetesDao.get_secret", side_effect=RuntimeError("kaboom"))
    def test_retrieve_secret_other_exception(self, mock_get):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/secrets/whatever/")
        self.assertEqual(resp.status_code, 500)

    def test_create_secret_invalid_payload(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # missing data for create
        payload = {
            "secrets_payload": [
                {"name": "s1", "action": "create", "type": "opaque", "namespace": "default"},
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 400)

    def test_create_secret_missing_payload_key(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.post("/secrets/", {}, format="json")
        self.assertEqual(resp.status_code, 400)

    @patch("api.drf.secrets.KubernetesDao.create_secret")
    def test_create_opaque_secret_success(self, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        payload = {
            "secrets_payload": [
                {
                    "name": "tok",
                    "action": "create",
                    "type": "opaque",
                    "namespace": "default",
                    "data": {"api-key": "12345"},
                }
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["operations_processed"], 1)
        self.assertEqual(resp.data["results"][0]["status"], "success")
        mock_create.assert_called_once()

    @patch("api.drf.secrets.KubernetesDao.create_secret")
    def test_create_container_registry_secret_success(self, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        payload = {
            "secrets_payload": [
                {
                    "name": "reg",
                    "action": "create",
                    "type": "container_registry",
                    "namespace": "default",
                    "data": {
                        "registry_server": "my-reg.com",
                        "username": "u",
                        "password": "p",
                        "email": "u@example.com",
                    },
                }
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["results"][0]["status"], "success")
        mock_create.assert_called_once()

    @patch("api.drf.secrets.KubernetesDao.update_secret")
    def test_update_secret_success(self, mock_update):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        payload = {
            "secrets_payload": [
                {
                    "name": "tok",
                    "action": "update",
                    "type": "opaque",
                    "namespace": "default",
                    "data": {"api-key": "new"},
                }
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["results"][0]["action"], "update")
        mock_update.assert_called_once()

    @patch("api.drf.secrets.KubernetesDao.update_secret")
    def test_update_container_registry_secret(self, mock_update):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        payload = {
            "secrets_payload": [
                {
                    "name": "reg",
                    "action": "update",
                    "type": "container_registry",
                    "namespace": "default",
                    "data": {
                        "registry_server": "my-reg.com",
                        "username": "u",
                        "password": "p",
                        "email": "u@example.com",
                    },
                }
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        mock_update.assert_called_once()

    def test_delete_secret_payload_rejected_by_schema(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # TODO(corrino-bug): SecretOperationSerializer requires `type`, but the secrets payload
        # schema forbids `type` for the "delete" action. So a `delete` action is currently
        # impossible to call successfully via the DRF endpoint — every payload either
        # fails DRF field validation (missing `type`) or schema validation (`type` present).
        payload = {
            "secrets_payload": [
                {"name": "tok", "action": "delete", "type": "opaque", "namespace": "default"},
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 400)

    @patch("api.drf.secrets.KubernetesDao.delete_secret")
    def test_delete_secret_via_serializer_bypass(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # Exercise _delete_secret directly to keep coverage on the delete path
        from api.drf.secrets import SecretsViewSet

        vs = SecretsViewSet()
        vs._delete_secret({"name": "tok"}, "default")
        mock_delete.assert_called_once_with(name="tok", namespace="default")

    @patch("api.drf.secrets.KubernetesDao.create_secret", side_effect=ApiException(status=409, reason="exists"))
    def test_create_secret_api_exception_records_error(self, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        payload = {
            "secrets_payload": [
                {
                    "name": "tok",
                    "action": "create",
                    "type": "opaque",
                    "namespace": "default",
                    "data": {"k": "v"},
                }
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["results"][0]["status"], "error")
        self.assertIn("create", resp.data["results"][0]["message"])

    @patch("api.drf.secrets.KubernetesDao.create_secret", side_effect=RuntimeError("kaboom"))
    def test_create_secret_unexpected_exception_records_error(self, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        payload = {
            "secrets_payload": [
                {
                    "name": "tok",
                    "action": "create",
                    "type": "opaque",
                    "namespace": "default",
                    "data": {"k": "v"},
                }
            ]
        }
        resp = self.client.post("/secrets/", payload, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["results"][0]["status"], "error")


# ----------------------------------------------------------------------------------------
# DeploymentViewSet / DeploymentLogsViewSet / DeploymentDigestViewSet / DeploymentGroupsViewSet
# (api/drf/deployment.py)
# ----------------------------------------------------------------------------------------


class DeploymentViewSetTests(_AuthenticatedAPITestCase):
    def _create_deployment(self, uuid="uuid-1", recipe_mode="service", recipe_id="rid", deployment_name="dep"):
        cmd = Digest()
        cmd.set_recipe({"recipe_mode": recipe_mode, "recipe_id": recipe_id, "deployment_name": deployment_name})
        Deployment.create_entry(cmd, uuid)
        return cmd

    def test_list_empty(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data, [])

    def test_list_with_entries(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self._create_deployment(uuid="uuid-a")
        resp = self.client.get("/deployment/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["deployment_uuid"], "uuid-a")

    def test_retrieve_not_found(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment/nonexistent/")
        self.assertEqual(resp.status_code, 404)

    def test_retrieve_success(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self._create_deployment(uuid="uuid-b", deployment_name="myname")
        resp = self.client.get("/deployment/uuid-b/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["deployment_uuid"], "uuid-b")

    @patch("api.drf.deployment.ControlPlaneManager.delete_deployment")
    def test_destroy_success(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.delete("/deployment/some-uuid/")
        self.assertEqual(resp.status_code, 200)
        mock_delete.assert_called_once_with(uuid="some-uuid")

    @patch("api.drf.deployment.ControlPlaneManager.delete_deployment", side_effect=Deployment.DoesNotExist())
    def test_destroy_not_found(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.delete("/deployment/missing/")
        self.assertEqual(resp.status_code, 404)

    @patch("api.drf.deployment.ControlPlaneManager.delete_deployment", side_effect=RuntimeError("x"))
    def test_destroy_internal_error(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.delete("/deployment/x/")
        self.assertEqual(resp.status_code, 500)

    @patch("api.drf.deployment.ControlPlaneManager.create_deployment")
    @patch("api.drf.deployment.ApiContractValidator")
    def test_create_validation_errors(self, mock_validator_cls, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        validator = mock_validator_cls.return_value
        validated_cmd = Mock(spec=Digest)
        validated_cmd.is_validation_errors_detected.return_value = True
        validated_cmd.get_validation_data.return_value = {"errors": ["bad recipe"]}
        validator.validate_recipe.return_value = validated_cmd

        resp = self.client.post("/deployment/", {"recipe_id": "r", "recipe_mode": "service"}, format="json")
        self.assertEqual(resp.status_code, 400)
        mock_create.assert_not_called()

    @patch("api.drf.deployment.ControlPlaneManager.create_deployment")
    @patch("api.drf.deployment.ApiContractValidator")
    def test_create_success(self, mock_validator_cls, mock_create):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        validator = mock_validator_cls.return_value
        validated_cmd = Mock(spec=Digest)
        validated_cmd.is_validation_errors_detected.return_value = False
        validated_cmd.get_validation_data.return_value = {}
        validator.validate_recipe.return_value = validated_cmd

        resp = self.client.post("/deployment/", {"recipe_id": "r", "recipe_mode": "service"}, format="json")
        self.assertEqual(resp.status_code, 200)
        mock_create.assert_called_once()

    @patch("api.drf.deployment.ApiContractValidator")
    def test_create_schema_validation_error(self, mock_validator_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        validator = mock_validator_cls.return_value
        validator.validate_recipe.side_effect = RecipeSchemaValidationError("schema bad")

        resp = self.client.post("/deployment/", {"x": 1}, format="json")
        self.assertEqual(resp.status_code, 400)

    @patch("api.drf.deployment.ApiContractValidator")
    def test_create_internal_error(self, mock_validator_cls):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        validator = mock_validator_cls.return_value
        validator.validate_recipe.side_effect = RuntimeError("boom")

        resp = self.client.post("/deployment/", {"x": 1}, format="json")
        self.assertEqual(resp.status_code, 500)


class DeploymentLogsViewSetTests(_AuthenticatedAPITestCase):
    def test_list_logs_empty(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment_logs/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data, [])

    def test_list_logs_with_entry(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        cmd.add_log("hello")
        Deployment.create_entry(cmd, "uuid-log-1")

        resp = self.client.get("/deployment_logs/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["uuid"], "uuid-log-1")

    def test_retrieve_logs_not_found(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment_logs/nope/")
        self.assertEqual(resp.status_code, 404)

    def test_retrieve_logs_success(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        cmd.add_log("hello")
        Deployment.create_entry(cmd, "uuid-log-2")

        resp = self.client.get("/deployment_logs/uuid-log-2/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["uuid"], "uuid-log-2")


class DeploymentDigestViewSetTests(_AuthenticatedAPITestCase):
    def test_digest_list_empty(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment_digests/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data, [])

    def test_digest_list_with_entry(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        Deployment.create_entry(cmd, "uuid-digest-1")

        resp = self.client.get("/deployment_digests/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)

    def test_digest_retrieve_not_found(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment_digests/missing/")
        self.assertEqual(resp.status_code, 404)

    def test_digest_retrieve_success(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "n"})
        Deployment.create_entry(cmd, "uuid-digest-2")

        resp = self.client.get("/deployment_digests/uuid-digest-2/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("digest", resp.data)


class DeploymentGroupsViewSetTests(_AuthenticatedAPITestCase):
    def _create_group_member(self, uuid, group_id="g1", group_name="grp", sub_name="sub-1"):
        cmd = Digest()
        cmd.set_recipe({"recipe_mode": "service", "recipe_id": "r", "deployment_name": "dn"})
        cmd.add_data("deployment_group_id", group_id)
        cmd.add_data("deployment_group_name", group_name)
        cmd.add_data("sub_deployment_name", sub_name)
        Deployment.create_entry(cmd, uuid)
        return cmd

    def test_groups_list_empty(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment_groups/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data, [])

    def test_groups_list_with_group(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self._create_group_member("uuid-g-a")
        resp = self.client.get("/deployment_groups/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]["deployment_group_id"], "g1")

    def test_groups_retrieve_not_found(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        resp = self.client.get("/deployment_groups/no-such/")
        self.assertEqual(resp.status_code, 404)

    def test_groups_retrieve_success(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self._create_group_member("uuid-g-b", group_id="g2", group_name="grp2")
        resp = self.client.get("/deployment_groups/g2/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["deployment_group_id"], "g2")
        self.assertEqual(resp.data["deployment_group_name"], "grp2")


class DeploymentModelStaticHelpersTest(TestCase):
    """Cover static / instance helpers on the Deployment ORM model."""

    def _make_cmd(self, recipe_mode="service"):
        cmd = Digest()
        cmd.set_recipe({"recipe_mode": recipe_mode, "recipe_id": "r", "deployment_name": "n"})
        return cmd

    def test_str_contains_id_and_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-str")
        entry = Deployment.get_entry(entry_id)
        rendered = str(entry)
        self.assertIn("Deployment", rendered)
        self.assertIn(str(entry.id), rendered)

    def test_get_id(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-getid")
        entry = Deployment.get_entry(entry_id)
        self.assertEqual(entry.get_id(), entry.id)

    def test_get_cmd_returns_digest(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-getcmd")
        entry = Deployment.get_entry(entry_id)
        recovered = entry.get_cmd()
        self.assertIsInstance(recovered, Digest)

    def test_is_state_active(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-active")
        entry = Deployment.get_entry(entry_id)
        self.assertTrue(entry.is_state_active())
        entry.state = Deployment.States.FAILED
        entry.save()
        self.assertFalse(entry.is_state_active())

    def test_is_ready_for_dependents_service_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd(recipe_mode="service")
        entry_id = Deployment.create_entry(cmd, "uuid-rfdsvc")
        entry = Deployment.get_entry(entry_id)
        entry.state = Deployment.States.MONITORING
        entry.save()
        self.assertTrue(entry.is_ready_for_dependents())
        entry.state = Deployment.States.ACTIVE
        entry.save()
        self.assertFalse(entry.is_ready_for_dependents())

    def test_is_ready_for_dependents_job_mode(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd(recipe_mode="job")
        entry_id = Deployment.create_entry(cmd, "uuid-rfdjob")
        entry = Deployment.get_entry(entry_id)
        entry.state = Deployment.States.COMPLETED
        entry.save()
        self.assertTrue(entry.is_ready_for_dependents())
        entry.state = Deployment.States.MONITORING
        entry.save()
        self.assertFalse(entry.is_ready_for_dependents())

    def test_is_transitioning_to_ready(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-trans")
        entry = Deployment.get_entry(entry_id)
        entry.state = Deployment.States.MONITORING
        entry.save()
        self.assertTrue(entry.is_transitioning_to_ready())
        entry.state = Deployment.States.ACTIVE
        entry.save()
        self.assertFalse(entry.is_transitioning_to_ready())

    def test_get_ready_states_for_dependents(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            Deployment.get_ready_states_for_dependents(),
            [Deployment.States.MONITORING, Deployment.States.COMPLETED],
        )

    def test_should_trigger_dependency_activation(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertTrue(Deployment.should_trigger_dependency_activation(Deployment.States.MONITORING))
        self.assertFalse(Deployment.should_trigger_dependency_activation(Deployment.States.ACTIVE))
        self.assertFalse(Deployment.should_trigger_dependency_activation(Deployment.States.COMPLETED))

    def test_delete_entry_existing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-del-yes")
        deleted = Deployment.delete_entry(entry_id)
        self.assertIsNotNone(deleted)
        self.assertIsNone(Deployment.get_entry(entry_id))

    def test_delete_entry_missing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        # Use a large id that won't exist
        result = Deployment.delete_entry(987654321)
        self.assertIsNone(result)

    def test_get_entry_missing_returns_none(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertIsNone(Deployment.get_entry(987654321))

    def test_is_entry_state_active(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-iesa")
        self.assertTrue(Deployment.is_entry_state_active(entry_id))

    def test_get_entry_state_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        entry_id = Deployment.create_entry(cmd, "uuid-gess")
        self.assertEqual(Deployment.get_entry_state_state(entry_id), Deployment.States.ACTIVE)

    def test_get_entry_by_uuid_found_and_missing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        Deployment.create_entry(cmd, "uuid-find-me")
        entry = Deployment.get_entry_by_uuid("uuid-find-me")
        self.assertIsNotNone(entry)
        self.assertEqual(entry.uuid, "uuid-find-me")
        self.assertIsNone(Deployment.get_entry_by_uuid("nonexistent-uuid"))

    def test_get_all_entries(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        Deployment.create_entry(cmd, "uuid-all-1")
        Deployment.create_entry(cmd, "uuid-all-2")
        results = Deployment.get_all_entries()
        self.assertGreaterEqual(len(results), 2)

    def test_filtered_entry_getters(self):
        """Cover the various get_*_entries staticmethods."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        states_to_create = {
            Deployment.States.ACTIVE: "uuid-state-active",
            Deployment.States.DEPLOYING: "uuid-state-deploy",
            Deployment.States.UNDEPLOYING: "uuid-state-undeploy",
            Deployment.States.MONITORING: "uuid-state-monitoring",
            Deployment.States.SCHEDULED: "uuid-state-sched",
            Deployment.States.FAILED: "uuid-state-failed",
            Deployment.States.SUSPENDED: "uuid-state-susp",
            Deployment.States.ARCHIVED: "uuid-state-arch",
            Deployment.States.COMPLETED: "uuid-state-done",
        }
        for state, uuid in states_to_create.items():
            entry_id = Deployment.create_entry(cmd, uuid)
            entry = Deployment.get_entry(entry_id)
            entry.state = state
            entry.save()

        # current_entries excludes ARCHIVED, SUSPENDED, CANCELED
        currents = Deployment.get_all_current_entries()
        current_states = {d.state for d in currents}
        self.assertNotIn(Deployment.States.ARCHIVED, current_states)
        self.assertNotIn(Deployment.States.SUSPENDED, current_states)

        # eligible: ACTIVE, DEPLOYING, MONITORING, UNDEPLOYING, SCHEDULED (but not COMPLETED)
        eligibles = Deployment.get_eligible_entries()
        eligible_states = {d.state for d in eligibles}
        self.assertIn(Deployment.States.ACTIVE, eligible_states)
        self.assertIn(Deployment.States.DEPLOYING, eligible_states)
        self.assertNotIn(Deployment.States.COMPLETED, eligible_states)

        # single-state getters
        self.assertGreaterEqual(len(Deployment.get_active_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_deploying_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_undeploying_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_monitoring_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_scheduled_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_failed_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_suspended_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_archived_entries()), 1)
        self.assertGreaterEqual(len(Deployment.get_completed_entries()), 1)

    def test_update_entry_persists_command(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        Deployment.create_entry(cmd, "uuid-upd")
        cmd.add_data("custom_key", "custom_value")
        updated = Deployment.update_entry(cmd)
        self.assertEqual(updated.command["data"]["custom_key"], "custom_value")

    def test_update_cmd_state_helpers(self):
        """Cover every update_cmd_<state> shortcut."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cmd = self._make_cmd()
        Deployment.create_entry(cmd, "uuid-states")

        Deployment.update_cmd_deploying(cmd)
        Deployment.update_cmd_monitoring(cmd)
        Deployment.update_cmd_undeploying(cmd)
        Deployment.update_cmd_completed(cmd)
        Deployment.update_cmd_scheduled(cmd)
        Deployment.update_cmd_suspended(cmd)
        Deployment.update_cmd_failed(cmd)
        Deployment.update_cmd_archived(cmd)
        Deployment.update_cmd_active(cmd)

        entry = Deployment.get_entry_by_uuid("uuid-states")
        self.assertEqual(entry.state, Deployment.States.ACTIVE)
