import logging
from django.test import TestCase

from api.control_plane.digest import Digest
from utils import JsonUtil
from django.conf import settings

from utils.utils_file import FileUtil
from utils.utils_yaml import YamlUtil

logger = logging.getLogger("manifest")

# @skip('skip / ManifestTest')
class ManifestTest(TestCase):

    def _is_deployment_groups_file(self, instance):
        """Check if the instance uses deployment_group format."""
        return "deployment_group" in instance

    def _get_single_recipe_files(self, directory):
        """Get all JSON files that are single recipes (not deployment groups)."""
        all_filenames = FileUtil.list_files_in_directory(directory, include_full_path=True)
        single_recipe_files = []
        
        for filename in all_filenames:
            if filename.endswith('.json'):
                try:
                    instance = JsonUtil.load_from_file(filename)
                    if not self._is_deployment_groups_file(instance):
                        single_recipe_files.append(filename)
                except Exception:
                    # Skip files that can't be loaded
                    continue
                    
        return single_recipe_files

    # @skip('skip / ManifestTest')
    def test_service_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")
        template_name = "recipe_service_template.yaml"

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            logging.info(yaml_manifest)


    # @skip('skip / ManifestTest')
    def test_job_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_job_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)

    def test_cleanup_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "cleanup_job_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    def test_ingress_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_ingress_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


    def test_db23ai_free_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "addon_db23ai_free_template.yaml"

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "payload_examples/")

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)

    def test_secrets_deployment_manifest_rendering(self):
        """Test that deployment templates render correctly with secrets."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_deployment_template.yaml"

        # Test recipe with container secret
        recipe_with_container_secret = {
            "recipe_mode": "service",
            "deployment_name": "test-service-with-container-secret",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": "phx-ocir-secret",
            "recipe_container_port": 8080,
            "recipe_replica_count": 1
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_container_secret)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify imagePullSecrets is present
        self.assertIn("imagePullSecrets:", yaml_manifest)
        self.assertIn("- name: phx-ocir-secret", yaml_manifest)

        # Test recipe with environment secrets
        recipe_with_env_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-service-with-env-secrets",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "OCI_USERNAME",
                    "secret_name": "oci-secrets",
                    "secret_key": "username"
                },
                {
                    "envvar_name": "HF_TOKEN",
                    "secret_name": "hf-secrets",
                    "secret_key": "token"
                }
            ],
            "recipe_container_port": 8080,
            "recipe_replica_count": 1
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_env_secrets)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify environment secrets are present
        self.assertIn("- name: OCI_USERNAME", yaml_manifest)
        self.assertIn("valueFrom:", yaml_manifest)
        self.assertIn("secretKeyRef:", yaml_manifest)
        self.assertIn("name: oci-secrets", yaml_manifest)
        self.assertIn("key: username", yaml_manifest)
        self.assertIn("- name: HF_TOKEN", yaml_manifest)
        self.assertIn("name: hf-secrets", yaml_manifest)
        self.assertIn("key: token", yaml_manifest)

        # Test recipe with both container and environment secrets
        recipe_with_both_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-service-with-both-secrets",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": "docker-secret",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "API_KEY",
                    "secret_name": "api-secrets",
                    "secret_key": "key"
                }
            ],
            "recipe_container_port": 8080,
            "recipe_replica_count": 1
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_both_secrets)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify both secrets are present
        self.assertIn("imagePullSecrets:", yaml_manifest)
        self.assertIn("- name: docker-secret", yaml_manifest)
        self.assertIn("- name: API_KEY", yaml_manifest)
        self.assertIn("name: api-secrets", yaml_manifest)
        self.assertIn("key: key", yaml_manifest)

    def test_secrets_job_manifest_rendering(self):
        """Test that job templates render correctly with secrets."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_job_template.yaml"

        # Test recipe with container secret
        recipe_with_container_secret = {
            "recipe_mode": "job",
            "deployment_name": "test-job-with-container-secret",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": "phx-ocir-secret"
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_container_secret)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify imagePullSecrets is present
        self.assertIn("imagePullSecrets:", yaml_manifest)
        self.assertIn("- name: phx-ocir-secret", yaml_manifest)

        # Test recipe with environment secrets
        recipe_with_env_secrets = {
            "recipe_mode": "job",
            "deployment_name": "test-job-with-env-secrets",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "DATABASE_URL",
                    "secret_name": "db-secrets",
                    "secret_key": "url"
                }
            ]
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_env_secrets)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify environment secrets are present
        self.assertIn("- name: DATABASE_URL", yaml_manifest)
        self.assertIn("valueFrom:", yaml_manifest)
        self.assertIn("secretKeyRef:", yaml_manifest)
        self.assertIn("name: db-secrets", yaml_manifest)
        self.assertIn("key: url", yaml_manifest)

    def test_secrets_leader_worker_set_manifest_rendering(self):
        """Test that leader-worker-set templates render correctly with secrets."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        template_name = "recipe_leader_worker_set_template.yaml"

        # Test recipe with container secret
        recipe_with_container_secret = {
            "recipe_mode": "service",
            "deployment_name": "test-lws-with-container-secret",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": "phx-ocir-secret",
            "recipe_container_port": 8080,
            "recipe_replica_count": 1,
            "multinode_num_nodes_to_use_from_shared_pool": 2
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_container_secret)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify imagePullSecrets is present in both leader and worker templates
        imagePullSecrets_count = yaml_manifest.count("imagePullSecrets:")
        self.assertEqual(imagePullSecrets_count, 2)  # Should appear in both leader and worker
        secret_name_count = yaml_manifest.count("- name: phx-ocir-secret")
        self.assertEqual(secret_name_count, 2)  # Should appear in both leader and worker

        # Test recipe with environment secrets
        recipe_with_env_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-lws-with-env-secrets",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "CLUSTER_CONFIG",
                    "secret_name": "cluster-secrets",
                    "secret_key": "config"
                }
            ],
            "recipe_container_port": 8080,
            "recipe_replica_count": 1,
            "multinode_num_nodes_to_use_from_shared_pool": 2
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_env_secrets)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify environment secrets are present in both leader and worker
        env_var_count = yaml_manifest.count("- name: CLUSTER_CONFIG")
        self.assertEqual(env_var_count, 2)  # Should appear in both leader and worker
        secret_ref_count = yaml_manifest.count("name: cluster-secrets")
        self.assertEqual(secret_ref_count, 2)  # Should appear in both leader and worker

    def test_secrets_manifest_rendering_without_secrets(self):
        """Test that templates render correctly when no secrets are provided."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Test deployment template without secrets
        recipe_without_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-service-no-secrets",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_port": 8080,
            "recipe_replica_count": 1
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_without_secrets)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        
        # Test all template types
        for template_name in ["recipe_deployment_template.yaml", "recipe_job_template.yaml", "recipe_leader_worker_set_template.yaml"]:
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            
            # Verify no secrets sections are present
            self.assertNotIn("imagePullSecrets:", yaml_manifest)
            self.assertNotIn("secretKeyRef:", yaml_manifest)

    def test_secrets_manifest_rendering_edge_cases(self):
        """Test edge cases for secrets rendering."""
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        # Test with empty environment secrets array
        recipe_with_empty_env_secrets = {
            "recipe_mode": "service",
            "deployment_name": "test-service-empty-env-secrets",
            "recipe_image_uri": "test/image:latest",
            "recipe_environment_secrets": [],
            "recipe_container_port": 8080,
            "recipe_replica_count": 1
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_empty_env_secrets)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name="recipe_deployment_template.yaml", variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Should not contain environment secret references
        self.assertNotIn("secretKeyRef:", yaml_manifest)

        # Test with special characters in secret names and keys
        recipe_with_special_chars = {
            "recipe_mode": "service",
            "deployment_name": "test-service-special-chars",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_secret_name": "my-ocir-secret_v2",
            "recipe_environment_secrets": [
                {
                    "envvar_name": "API_KEY_V2",
                    "secret_name": "api-secrets_v2",
                    "secret_key": "key-value"
                }
            ],
            "recipe_container_port": 8080,
            "recipe_replica_count": 1
        }

        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe_with_special_chars)
        recipe = result[0].get_recipe()
        internals = result[0].get_internals()
        identifiers = result[0].get_identifiers()
        yaml_manifest = YamlUtil.render_yaml_from_template(template_name="recipe_deployment_template.yaml", variables=recipe,
                                                           internals=internals, identifiers=identifiers)
        
        # Verify special characters are preserved
        self.assertIn("- name: my-ocir-secret_v2", yaml_manifest)
        self.assertIn("- name: API_KEY_V2", yaml_manifest)
        self.assertIn("name: api-secrets_v2", yaml_manifest)
        self.assertIn("key: key-value", yaml_manifest)

    # @skip('skip / ManifestTest')
    def test_shared_pool_service_manifest_rendering(self):

        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        schema = JsonUtil.get_payload_schema_from_combined_schema()
        filenames = self._get_single_recipe_files(settings.CP_JSON_SCHEMA_DIR + "shared_node_pool_examples/")
        template_name = "recipe_service_template.yaml"

        for filename in filenames:

            instance = JsonUtil.load_from_file(filename)
            JsonUtil.validate_json_schema(instance=instance, schema=schema)

            cmd = Digest()
            result = cmd.accept_contract_recipe(instance)
            # For single recipes, result should be a list with one digest
            recipe = result[0].get_recipe()
            internals = result[0].get_internals()
            identifiers = result[0].get_identifiers()
            yaml_manifest = YamlUtil.render_yaml_from_template(template_name=template_name, variables=recipe,
                                                               internals=internals, identifiers=identifiers)
            # logging.info(yaml_manifest)


class ProbeSchemeRenderingTest(TestCase):
    """Verify recipe_*_probe_params.scheme is honored.

    Before the fix, the deployment template hardcoded httpGet for all three
    probes, so a TCP-only service (Postgres, Redis) declared with
    scheme=TCP got HTTP probes pointing at its native protocol port and
    never reached Ready.
    """

    def _render(self, probe_key, probe_params):
        recipe = {
            "recipe_mode": "service",
            "deployment_name": "probe-test",
            "recipe_image_uri": "test/image:latest",
            "recipe_container_port": 5432,
            "recipe_replica_count": 1,
            probe_key: probe_params,
        }
        cmd = Digest()
        result = cmd.accept_contract_recipe(recipe)
        return YamlUtil.render_yaml_from_template(
            template_name="recipe_deployment_template.yaml",
            variables=result[0].get_recipe(),
            internals=result[0].get_internals(),
            identifiers=result[0].get_identifiers(),
        )

    def test_readiness_tcp_renders_tcpSocket(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        manifest = self._render("recipe_readiness_probe_params", {
            "port": 5432, "scheme": "TCP", "initial_delay_seconds": 5,
            "period_seconds": 10, "timeout_seconds": 3, "failure_threshold": 3,
        })
        self.assertIn("readinessProbe:", manifest)
        self.assertIn("tcpSocket:", manifest)
        # No httpGet inside the readinessProbe block
        block = manifest.split("readinessProbe:")[1].split("initialDelaySeconds")[0]
        self.assertNotIn("httpGet:", block)

    def test_readiness_http_renders_httpGet_with_scheme(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        manifest = self._render("recipe_readiness_probe_params", {
            "port": 8000, "scheme": "HTTP", "endpoint_path": "/health",
            "initial_delay_seconds": 5, "period_seconds": 10,
            "timeout_seconds": 3, "failure_threshold": 3,
        })
        self.assertIn("readinessProbe:", manifest)
        self.assertIn("httpGet:", manifest)
        self.assertIn("path: /health", manifest)
        self.assertIn("scheme: HTTP", manifest)
        self.assertNotIn("tcpSocket:", manifest)

    def test_readiness_scheme_omitted_defaults_to_httpGet(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        manifest = self._render("recipe_readiness_probe_params", {
            "port": 8000, "endpoint_path": "/health",
            "initial_delay_seconds": 5, "period_seconds": 10,
            "timeout_seconds": 3, "failure_threshold": 3,
        })
        self.assertIn("httpGet:", manifest)
        self.assertIn("scheme: HTTP", manifest)
        self.assertNotIn("tcpSocket:", manifest)

    def test_liveness_tcp_renders_tcpSocket(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        manifest = self._render("recipe_liveness_probe_params", {
            "port": 6379, "scheme": "TCP", "initial_delay_seconds": 5,
            "period_seconds": 10, "timeout_seconds": 3, "failure_threshold": 3,
        })
        self.assertIn("livenessProbe:", manifest)
        self.assertIn("tcpSocket:", manifest)
        block = manifest.split("livenessProbe:")[1].split("initialDelaySeconds")[0]
        self.assertNotIn("httpGet:", block)

    def test_startup_tcp_renders_tcpSocket(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        manifest = self._render("recipe_startup_probe_params", {
            "port": 7687, "scheme": "TCP", "initial_delay_seconds": 5,
            "period_seconds": 10, "timeout_seconds": 3, "failure_threshold": 3,
        })
        self.assertIn("startupProbe:", manifest)
        self.assertIn("tcpSocket:", manifest)
        block = manifest.split("startupProbe:")[1].split("initialDelaySeconds")[0]
        self.assertNotIn("httpGet:", block)
