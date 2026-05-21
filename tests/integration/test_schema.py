# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Offline schema-only tests for every recipe in ``sample_blueprints/``.

These DON'T require ``RUN_INTEGRATION_TESTS=1`` or a running server — they
load ``combined_schema.json`` from the repo and validate each sample recipe
locally. They run on every unit-test invocation so a broken recipe in
``sample_blueprints/`` fails CI immediately.
"""

from __future__ import annotations

import json
import logging
import pathlib
import re

import jsonschema
from django.test import TestCase

logger = logging.getLogger("test")

ROOT = pathlib.Path(__file__).resolve().parents[2]
SAMPLE_BLUEPRINTS = ROOT / "sample_blueprints"
COMBINED_SCHEMA = ROOT / "api" / "json_schema" / "combined_schema.json"


def _load_schemas():
    combined = json.loads(COMBINED_SCHEMA.read_text())
    rp = combined["$defs"]["recipe_payload"]
    payload = {
        "type": "object",
        "properties": rp["properties"],
        "required": rp.get("required", []),
        "additionalProperties": False,
    }
    dg = {"$defs": combined["$defs"], **combined["properties"]["deployment_group"]}
    return payload, dg


def _iter_sample_recipes():
    for path in sorted(SAMPLE_BLUEPRINTS.rglob("*.json")):
        if path.parent == SAMPLE_BLUEPRINTS:
            continue
        yield path


class SampleBlueprintsSchemaTest(TestCase):
    """Every recipe in sample_blueprints/ must satisfy the JSON schema."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.payload_schema, cls.dg_schema = _load_schemas()

    def test_every_recipe_validates_against_schema(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        problems = []
        for path in _iter_sample_recipes():
            recipe = json.loads(path.read_text())
            rel = path.relative_to(ROOT)
            try:
                if "deployment_group" in recipe:
                    for sub in recipe["deployment_group"]["deployments"]:
                        jsonschema.validate(sub["recipe"], self.payload_schema)
                    jsonschema.validate(recipe["deployment_group"], self.dg_schema)
                else:
                    jsonschema.validate(recipe, self.payload_schema)
            except jsonschema.ValidationError as e:
                path_repr = ".".join(str(p) for p in e.absolute_path) or "(root)"
                problems.append(f"  {rel}: {path_repr} -> {e.message[:200]}")
        if problems:
            self.fail("Sample-blueprint schema violations:\n" + "\n".join(problems))

    def test_variable_references_point_to_known_exports(self):
        """For deployment_group recipes, every `${name.export}` must resolve."""
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        ref_re = re.compile(r"\$\{([^.]+)\.([^}]+)\}")
        problems = []
        for path in _iter_sample_recipes():
            recipe = json.loads(path.read_text())
            if "deployment_group" not in recipe:
                continue
            deps = {d["name"]: d for d in recipe["deployment_group"]["deployments"]}
            exports = {n: set(d.get("exports", [])) for n, d in deps.items()}
            for name, dep in deps.items():
                for target, var in _find_refs(dep.get("recipe", {}), ref_re):
                    if target not in deps:
                        problems.append(
                            f"  {path.relative_to(ROOT)} :: "
                            f"{name} references unknown ${{{target}.{var}}}"
                        )
                    elif var not in exports[target]:
                        problems.append(
                            f"  {path.relative_to(ROOT)} :: "
                            f"{name} reads ${{{target}.{var}}} but {target} "
                            f"does not export {var}"
                        )
        if problems:
            self.fail("Variable-reference problems:\n" + "\n".join(problems))


def _find_refs(obj, ref_re, _skip=frozenset({"recipe_configmaps"})):
    """Yield (target, export) for every ${name.export} in ``obj``, skipping
    configmap content (Corrino's resolver does the same)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in _skip:
                continue
            yield from _find_refs(v, ref_re, _skip)
    elif isinstance(obj, list):
        for v in obj:
            yield from _find_refs(v, ref_re, _skip)
    elif isinstance(obj, str):
        for m in ref_re.findall(obj):
            yield m
