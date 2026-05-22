# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Unit tests for `api.control_plane.cluster_interface.instance_agent_config`."""

import logging
import unittest

from api.control_plane.cluster_interface.instance_agent_config import InstanceAgentConfigBuilder

logger = logging.getLogger("test")


class InstanceAgentConfigBuilderTests(unittest.TestCase):
    def test_build_defaults(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = InstanceAgentConfigBuilder().build()
        self.assertFalse(cfg.is_monitoring_disabled)
        self.assertFalse(cfg.is_management_disabled)
        self.assertFalse(cfg.are_all_plugins_disabled)
        self.assertEqual(cfg.plugins_config, [])

    def test_disable_all_chains(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = InstanceAgentConfigBuilder().disable_all_plugins().disable_monitoring().disable_management().build()
        self.assertTrue(cfg.is_monitoring_disabled)
        self.assertTrue(cfg.is_management_disabled)
        self.assertTrue(cfg.are_all_plugins_disabled)

    def test_disable_explicit_false(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = (
            InstanceAgentConfigBuilder()
            .disable_all_plugins(False)
            .disable_monitoring(False)
            .disable_management(False)
            .build()
        )
        self.assertFalse(cfg.are_all_plugins_disabled)

    def test_add_plugin(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        cfg = (
            InstanceAgentConfigBuilder()
            .add_plugin("Management Agent")
            .add_plugin("Custom Logs Monitoring", state="DISABLED")
            .build()
        )
        self.assertEqual(len(cfg.plugins_config), 2)
        self.assertEqual(cfg.plugins_config[0].name, "Management Agent")
        self.assertEqual(cfg.plugins_config[0].desired_state, "ENABLED")
        self.assertEqual(cfg.plugins_config[1].desired_state, "DISABLED")
