# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
import re

from api.control_plane.digest import Digest

from .abstract_validator import AbstractValidator

logger = logging.getLogger("control")


class DeploymentGroupValidator(AbstractValidator):
    prefix = "Deployment Group"

    @classmethod
    def validate(cls, cmd: Digest):
        """
        Handle deployment group validation by:
        1. Extracting individual sub-deployments
        2. Validating each sub-deployment individually using existing validator logic
        3. Running deployment group specific validations
        """
        try:
            # Extract sub-deployments into individual command objects
            sub_deployment_digests = cmd.accept_contract_recipe(cmd.get_recipe())

            # Import here to avoid circular imports
            from .api_contract_validator import ApiContractValidator

            # Validate each sub-deployment individually using existing logic
            for sub_digest in sub_deployment_digests:
                ApiContractValidator.validate_digest(cmd=sub_digest)
                # Aggregate validation results back to main command
                cls._aggregate_validation_results(cmd, sub_digest)

            # Run deployment group specific validations
            cls.check_deployment_group_constraints(cmd=cmd)

            return cmd

        except Exception as e:
            cmd.log_validation_error(f"Deployment Group / Error processing: {e}")
            return cmd

    @classmethod
    def _aggregate_validation_results(cls, main_cmd: Digest, sub_cmd: Digest):
        """
        Aggregate validation errors and warnings from sub-deployment to main command.
        """
        sub_deployment_name = sub_cmd.get_sub_deployment_name() or sub_cmd.get_deployment_name()

        if sub_cmd.is_validation_errors_detected():
            for error in sub_cmd.get_validation_errors():
                main_cmd.log_validation_error(f"[{sub_deployment_name}] {error}")

        if sub_cmd.is_validation_warnings_detected():
            for warning in sub_cmd.get_validation_warnings():
                main_cmd.log_validation_warning(f"[{sub_deployment_name}] {warning}")

    @classmethod
    def check_deployment_group_constraints(cls, cmd: Digest):
        """
        Validate deployment group specific concerns:
        - Circular dependencies
        - Duplicate deployment names
        - Dependency references to non-existent deployments
        - Export declarations
        """
        logger.info("Validating deployment group specific constraints")
        if not cmd.is_deployment_group():
            return

        cls.check_deployment_name_uniqueness(cmd=cmd)
        cls.check_circular_dependencies(cmd=cmd)
        cls.check_dependency_references(cmd=cmd)
        cls.check_exports_declared(cmd=cmd)

    @classmethod
    def check_deployment_name_uniqueness(cls, cmd: Digest):
        """Check for duplicate deployment names within the group"""
        recipe = cmd.get_recipe()
        deployment_group = recipe.get(cmd.recipe_key_deployment_group, {})
        deployments = deployment_group.get("deployments", [])

        names = []
        for deployment in deployments:
            name = deployment.get("name")
            if name in names:
                cmd.log_validation_error(f"{cls.prefix} / Duplicate deployment name: {name}")
            names.append(name)

    @classmethod
    def check_circular_dependencies(cls, cmd: Digest):
        """Check for circular dependencies in the deployment group"""
        recipe = cmd.get_recipe()
        deployment_group = recipe.get(cmd.recipe_key_deployment_group, {})
        deployments = deployment_group.get("deployments", [])

        # Build dependency graph
        graph = {}
        for deployment in deployments:
            name = deployment.get("name")
            depends_on = deployment.get("depends_on", [])
            graph[name] = depends_on

        # Check for cycles using DFS
        visited = set()
        rec_stack = set()

        def has_cycle(node):
            if node in rec_stack:
                return True
            if node in visited:
                return False

            visited.add(node)
            rec_stack.add(node)

            for neighbor in graph.get(node, []):
                if has_cycle(neighbor):
                    return True

            rec_stack.remove(node)
            return False

        for deployment_name in graph:
            if has_cycle(deployment_name):
                cmd.log_validation_error(f"{cls.prefix} / Circular dependency detected involving: {deployment_name}")
                break

    @classmethod
    def check_dependency_references(cls, cmd: Digest):
        """Check that all dependency references point to valid deployments in the group"""
        recipe = cmd.get_recipe()
        deployment_group = recipe.get(cmd.recipe_key_deployment_group, {})
        deployments = deployment_group.get("deployments", [])

        # Get all deployment names
        deployment_names = set(deployment.get("name") for deployment in deployments)

        # Check each deployment's dependencies
        for deployment in deployments:
            name = deployment.get("name")
            depends_on = deployment.get("depends_on", [])

            for dependency in depends_on:
                if dependency not in deployment_names:
                    cmd.log_validation_error(
                        f"{cls.prefix} / Deployment '{name}' depends on non-existent deployment: '{dependency}'"
                    )

    @classmethod
    def check_exports_declared(cls, cmd: Digest):
        """Check that deployments export the variables they are referenced for"""
        recipe = cmd.get_recipe()
        deployment_group = recipe.get(cmd.recipe_key_deployment_group, {})
        deployments = deployment_group.get("deployments", [])

        # Build a map of deployment name to its exports
        exports_map = {}
        for deployment in deployments:
            name = deployment.get("name")
            exports = deployment.get("exports", [])
            exports_map[name] = exports

        # Check each deployment's recipe for variable references
        for deployment in deployments:
            deployment_name = deployment.get("name")
            recipe_obj = deployment.get("recipe", {})

            # Find variable references in the recipe
            variable_refs = cls._find_variable_references(recipe_obj)

            # Check if referenced deployments export the required variables
            for ref_deployment, ref_variable in variable_refs:
                if ref_deployment in exports_map:
                    if ref_variable not in exports_map[ref_deployment]:
                        cmd.log_validation_error(
                            f"{cls.prefix} / Deployment '{deployment_name}' references "
                            f"'{ref_deployment}.{ref_variable}' "
                            f"but '{ref_deployment}' does not export '{ref_variable}'"
                        )
                else:
                    cmd.log_validation_error(
                        f"{cls.prefix} / Deployment '{deployment_name}' references "
                        f"unknown deployment '{ref_deployment}'"
                    )

    @classmethod
    def _find_variable_references(cls, obj, skip_keys=None):
        """Find variable references like ${deployment.variable} in a recipe object"""
        if skip_keys is None:
            skip_keys = {"recipe_configmaps"}
        variable_refs = []

        def search_object(item, current_key=None):
            if isinstance(item, dict):
                for key, value in item.items():
                    if key not in skip_keys:
                        search_object(value, key)
            elif isinstance(item, list):
                for value in item:
                    search_object(value, current_key)
            elif isinstance(item, str):
                # Look for ${deployment.variable} pattern
                matches = re.findall(r"\$\{([^.]+)\.([^}]+)\}", item)
                for match in matches:
                    ref_deployment, ref_variable = match
                    variable_refs.append((ref_deployment, ref_variable))

        search_object(obj)
        return variable_refs
