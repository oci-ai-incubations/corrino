# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
from unittest.mock import Mock, patch

from django.test import TestCase
from kubernetes.client.rest import ApiException

from api.control_plane.digest import Digest
from api.exceptions import ProvisioningError
from api.handlers.recipe_pvc import (
    PVC_NAMESPACE,
    PVC_STORAGE_CLASS,
    RecipePVCCommissionHandler,
    RecipePVCDecommissionHandler,
)
from api.models.deployment import Deployment

logger = logging.getLogger("test")


def _make_existing_pvc(size: str = "100Gi", storage_class: str = PVC_STORAGE_CLASS):
    """Build a Mock that mimics V1PersistentVolumeClaim.spec.{resources.requests, storage_class_name}."""
    pvc = Mock()
    pvc.spec.resources.requests = {"storage": size}
    pvc.spec.storage_class_name = storage_class
    return pvc


def _pvc(name: str, size_gb: int = 100, mount: str = "/data"):
    return {
        "name": name,
        "mount_location": mount,
        "volume_size_in_gbs": size_gb,
        "volume_size_in_gbs_with_units": f"{size_gb}Gi",
    }


class RecipePVCCommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)
        self.cmd.get_internals.return_value = {}

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(RecipePVCCommissionHandler.get_display_name(), "Recipe PVC")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            RecipePVCCommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.DEPLOYING,
        )

    def test_no_pvcs_declared_skips(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_pvcs_list.return_value = []
        self.assertTrue(RecipePVCCommissionHandler.handle_step(self.cmd))
        self.cmd.should_use_existing_pvcs.assert_not_called()

    @patch("api.handlers.recipe_pvc.ClusterInterface.apply_manifest_if_needed")
    def test_flag_off_applies_full_list(self, mock_apply):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pvcs = [_pvc("a"), _pvc("b")]
        internals = {}
        self.cmd.get_recipe_pvcs_list.return_value = pvcs
        self.cmd.should_use_existing_pvcs.return_value = False
        self.cmd.get_internals.return_value = internals
        mock_apply.return_value = True

        self.assertTrue(RecipePVCCommissionHandler.handle_step(self.cmd))
        self.assertEqual(internals["pvcs_to_create"], pvcs)
        mock_apply.assert_called_once_with(cmd=self.cmd, context_key="recipe_pvc")

    @patch("api.handlers.recipe_pvc.KubernetesDao.get_pvc")
    @patch("api.handlers.recipe_pvc.ClusterInterface.apply_manifest_if_needed")
    def test_flag_on_none_exist_creates_all(self, mock_apply, mock_get_pvc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pvcs = [_pvc("a"), _pvc("b")]
        internals = {}
        self.cmd.get_recipe_pvcs_list.return_value = pvcs
        self.cmd.should_use_existing_pvcs.return_value = True
        self.cmd.get_internals.return_value = internals
        mock_get_pvc.side_effect = ApiException(status=404)
        mock_apply.return_value = True

        self.assertTrue(RecipePVCCommissionHandler.handle_step(self.cmd))
        self.assertEqual(internals["pvcs_to_create"], pvcs)
        self.assertEqual(mock_get_pvc.call_count, 2)
        mock_apply.assert_called_once()

    @patch("api.handlers.recipe_pvc.KubernetesDao.get_pvc")
    @patch("api.handlers.recipe_pvc.ClusterInterface.apply_manifest_if_needed")
    def test_flag_on_all_exist_skips_apply(self, mock_apply, mock_get_pvc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        pvcs = [_pvc("a", 100), _pvc("b", 100)]
        internals = {}
        self.cmd.get_recipe_pvcs_list.return_value = pvcs
        self.cmd.should_use_existing_pvcs.return_value = True
        self.cmd.get_internals.return_value = internals
        mock_get_pvc.return_value = _make_existing_pvc(size="100Gi")

        self.assertTrue(RecipePVCCommissionHandler.handle_step(self.cmd))
        self.assertEqual(internals["pvcs_to_create"], [])
        mock_apply.assert_not_called()

    @patch("api.handlers.recipe_pvc.KubernetesDao.get_pvc")
    @patch("api.handlers.recipe_pvc.ClusterInterface.apply_manifest_if_needed")
    def test_flag_on_mixed_creates_only_missing(self, mock_apply, mock_get_pvc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        existing = _pvc("a", 100)
        missing = _pvc("b", 50)
        internals = {}
        self.cmd.get_recipe_pvcs_list.return_value = [existing, missing]
        self.cmd.should_use_existing_pvcs.return_value = True
        self.cmd.get_internals.return_value = internals
        mock_get_pvc.side_effect = [_make_existing_pvc(size="100Gi"), ApiException(status=404)]
        mock_apply.return_value = True

        self.assertTrue(RecipePVCCommissionHandler.handle_step(self.cmd))
        self.assertEqual(internals["pvcs_to_create"], [missing])
        mock_apply.assert_called_once_with(cmd=self.cmd, context_key="recipe_pvc")
        mock_get_pvc.assert_any_call(name="a", namespace=PVC_NAMESPACE)
        mock_get_pvc.assert_any_call(name="b", namespace=PVC_NAMESPACE)

    @patch("api.handlers.recipe_pvc.KubernetesDao.get_pvc")
    def test_flag_on_size_mismatch_raises(self, mock_get_pvc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_pvcs_list.return_value = [_pvc("a", 100)]
        self.cmd.should_use_existing_pvcs.return_value = True
        mock_get_pvc.return_value = _make_existing_pvc(size="50Gi")

        with self.assertRaises(ProvisioningError) as cm:
            RecipePVCCommissionHandler.handle_step(self.cmd)
        self.assertIn("size", str(cm.exception))

    @patch("api.handlers.recipe_pvc.KubernetesDao.get_pvc")
    def test_flag_on_storage_class_mismatch_raises(self, mock_get_pvc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_pvcs_list.return_value = [_pvc("a", 100)]
        self.cmd.should_use_existing_pvcs.return_value = True
        mock_get_pvc.return_value = _make_existing_pvc(size="100Gi", storage_class="other-sc")

        with self.assertRaises(ProvisioningError) as cm:
            RecipePVCCommissionHandler.handle_step(self.cmd)
        self.assertIn("storageClass", str(cm.exception))

    @patch("api.handlers.recipe_pvc.KubernetesDao.get_pvc")
    def test_flag_on_non_404_api_error_propagates(self, mock_get_pvc):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_pvcs_list.return_value = [_pvc("a", 100)]
        self.cmd.should_use_existing_pvcs.return_value = True
        mock_get_pvc.side_effect = ApiException(status=500)

        with self.assertRaises(ApiException):
            RecipePVCCommissionHandler.handle_step(self.cmd)


class RecipePVCDecommissionHandlerTests(TestCase):
    def setUp(self):
        self.cmd = Mock(spec=Digest)

    def test_get_display_name(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(RecipePVCDecommissionHandler.get_display_name(), "Recipe PVC")

    def test_get_nominal_deployment_state(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.assertEqual(
            RecipePVCDecommissionHandler.get_nominal_deployment_state(self.cmd),
            Deployment.States.UNDEPLOYING,
        )

    def test_no_pvcs_skips(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_pvcs_list.return_value = []
        self.assertTrue(RecipePVCDecommissionHandler.handle_step(self.cmd))
        self.cmd.should_retain_pvcs_after_undeploy.assert_not_called()

    def test_retain_true_skips_delete(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_pvcs_list.return_value = [_pvc("a")]
        self.cmd.should_retain_pvcs_after_undeploy.return_value = True
        self.assertTrue(RecipePVCDecommissionHandler.handle_step(self.cmd))

    @patch("api.handlers.recipe_pvc.ClusterInterface.delete_manifest_if_needed")
    def test_retain_false_deletes(self, mock_delete):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        self.cmd.get_recipe_pvcs_list.return_value = [_pvc("a")]
        self.cmd.should_retain_pvcs_after_undeploy.return_value = False
        mock_delete.return_value = True
        self.assertTrue(RecipePVCDecommissionHandler.handle_step(self.cmd))
        mock_delete.assert_called_once_with(cmd=self.cmd, context_key="recipe_pvc")
