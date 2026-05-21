# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Integration tests for the /validate/ endpoint.

These exercise the FULL validator stack — schema, business-rule, deployment-
group constraints — against a running Corrino server. They don't create any
K8s/OCI resources.
"""

from __future__ import annotations

import json
import logging
import os
import pathlib
import unittest

from tests.integration._client import CorrinoClient

logger = logging.getLogger("test")

SAMPLE_BLUEPRINTS = pathlib.Path(__file__).resolve().parents[2] / "sample_blueprints"


def _should_skip() -> bool:
    return os.environ.get("RUN_INTEGRATION_TESTS", "").lower() not in ("1", "true", "yes")


def _iter_sample_recipes():
    for path in sorted(SAMPLE_BLUEPRINTS.rglob("*.json")):
        # Skip top-level metadata files
        if path.parent == SAMPLE_BLUEPRINTS:
            continue
        yield path


@unittest.skipIf(_should_skip(), "RUN_INTEGRATION_TESTS=1 not set")
class SampleBlueprintsValidateTest(unittest.TestCase):
    """Every JSON in sample_blueprints/ must pass /validate/."""

    @classmethod
    def setUpClass(cls):
        cls.client = CorrinoClient()

    def test_sample_blueprints_all_validate(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        failures: list[tuple[pathlib.Path, int, dict]] = []
        for path in _iter_sample_recipes():
            with path.open() as f:
                recipe = json.load(f)
            code, body = self.client.validate(recipe)
            if code not in (200, 202):
                failures.append((path, code, body))
            else:
                errs = body.get("errors", [])
                if errs:
                    failures.append((path, code, body))
        if failures:
            msg = "\n".join(
                f"  {p.relative_to(SAMPLE_BLUEPRINTS)}: HTTP {c}  errors={b.get('errors', b)}"
                for p, c, b in failures
            )
            self.fail(f"{len(failures)} sample blueprint(s) failed /validate/:\n{msg}")


@unittest.skipIf(_should_skip(), "RUN_INTEGRATION_TESTS=1 not set")
class ValidatorRejectionsTest(unittest.TestCase):
    """Negative cases — the validator should refuse these."""

    @classmethod
    def setUpClass(cls):
        cls.client = CorrinoClient()

    def _expect_error(self, recipe: dict, fragment: str):
        code, body = self.client.validate(recipe)
        self.assertEqual(code, 400, f"Expected 400, got {code}: {body}")
        errs = " | ".join(body.get("errors", []))
        self.assertIn(fragment, errs, f"Expected '{fragment}' in errors, got: {errs}")

    def test_missing_recipe_mode_is_rejected(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        recipe = {"deployment_name": "no-mode", "recipe_image_uri": "alpine"}
        self._expect_error(recipe, "recipe_mode")

    def test_deployment_group_with_circular_deps_is_rejected(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        recipe = {
            "deployment_group": {
                "name": "cycle-test",
                "deployments": [
                    {
                        "name": "a",
                        "depends_on": ["b"],
                        "recipe": _minimal_service("a"),
                    },
                    {
                        "name": "b",
                        "depends_on": ["a"],
                        "recipe": _minimal_service("b"),
                    },
                ],
            }
        }
        self._expect_error(recipe, "Circular dependency")

    def test_deployment_group_with_unknown_dependency_is_rejected(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        recipe = {
            "deployment_group": {
                "name": "missing-dep-test",
                "deployments": [
                    {
                        "name": "a",
                        "depends_on": ["does-not-exist"],
                        "recipe": _minimal_service("a"),
                    }
                ],
            }
        }
        self._expect_error(recipe, "non-existent deployment")

    def test_deployment_group_with_undeclared_export_is_rejected(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        recipe = {
            "deployment_group": {
                "name": "missing-export-test",
                "deployments": [
                    {
                        "name": "a",
                        "exports": [],  # intentionally empty
                        "recipe": _minimal_service("a"),
                    },
                    {
                        "name": "b",
                        "depends_on": ["a"],
                        "recipe": {
                            **_minimal_service("b"),
                            "recipe_container_env": [
                                {"key": "A_HOST", "value": "${a.internal_dns_name}"}
                            ],
                        },
                    },
                ],
            }
        }
        self._expect_error(recipe, "does not export")


def _minimal_service(name: str) -> dict:
    """A recipe block that passes payload_schema validation."""
    return {
        "recipe_id": name,
        "recipe_mode": "service",
        "deployment_name": name,
        "recipe_image_uri": "docker.io/library/alpine:3.20",
        "recipe_container_port": "8080",
        "recipe_replica_count": 1,
        "recipe_node_shape": "VM.Standard.E5.Flex",
        "recipe_flex_shape_ocpu_count": 1,
        "recipe_flex_shape_memory_size_in_gbs": 4,
        "recipe_use_shared_node_pool": True,
        "skip_capacity_validation": True,
        "skip_quota_validation": True,
    }
