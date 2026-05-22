# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import base64
import json
import logging

from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_serializer,
    inline_serializer,
)
from kubernetes.client import V1ObjectMeta, V1Secret
from kubernetes.client.exceptions import ApiException
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet

from api.exceptions import RecipeSchemaValidationError
from api.sdk.k8s_dao import KubernetesDao
from utils import performance
from utils.utils_json import JsonUtil

logger = logging.getLogger("drf")

# ----------------------------------------------------------------------------------------
# Reusable Examples
# ----------------------------------------------------------------------------------------

CREATE_OPAQUE_EXAMPLE = OpenApiExample(
    "Create opaque secret",
    summary="Opaque secret (API keys/tokens)",
    value={
        "secrets_payload": [
            {
                "name": "hf-secret",
                "action": "create",
                "type": "opaque",
                "namespace": "default",
                "data": {"hf-token": "hf_abc123456789...", "api-key": "sk_xyz789012345..."},
            }
        ]
    },
    request_only=True,
)

CREATE_REGISTRY_EXAMPLE = OpenApiExample(
    "Create container registry secret",
    summary="Create credentials for private container registry",
    value={
        "secrets_payload": [
            {
                "name": "registry-creds",
                "action": "create",
                "type": "container_registry",
                "namespace": "default",
                "data": {
                    "registry_server": "my-registry.com",
                    "username": "myuser",
                    "password": "mypassword",
                    "email": "user@example.com",
                },
            }
        ]
    },
    request_only=True,
)

BATCH_OPS_EXAMPLE_REQUEST = OpenApiExample(
    "Batch operations",
    summary="Multiple operations in one request",
    value={
        "secrets_payload": [
            {"name": "old-secret", "action": "delete", "type": "opaque", "namespace": "default"},
            {
                "name": "new-secret",
                "action": "create",
                "type": "opaque",
                "namespace": "default",
                "data": {"api-token": "new_token_value"},
            },
        ]
    },
    request_only=True,
)

BATCH_OPS_SUCCESS_EXAMPLE_RESPONSE = OpenApiExample(
    "Success response",
    summary="Successful batch operation results",
    value={
        "operations_processed": 2,
        "results": [
            {
                "action": "delete",
                "name": "old-secret",
                "namespace": "default",
                "status": "success",
                "message": "Secret 'old-secret' deleted successfully",
            },
            {
                "action": "create",
                "name": "new-secret",
                "namespace": "default",
                "status": "success",
                "message": "Secret 'new-secret' created successfully",
            },
        ],
    },
    response_only=True,
    status_codes=["200"],
)

VALIDATION_EXAMPLE = OpenApiExample(
    "Validation error",
    summary="Missing required fields",
    value={
        "detail": "Schema validation error: Invalid input",
        "errors": {
            "secrets_payload[0].name": ["This field is required."],
            "secrets_payload[0].action": ["This field is required."],
        },
    },
)

REGISTRY_VALIDATION_EXAMPLE = OpenApiExample(
    "Container registry validation error",
    summary="Invalid container registry data",
    value={
        "detail": "Invalid container registry data",
        "errors": {"data.registry_server": ["This field is required."], "data.email": ["Enter a valid email address."]},
    },
)


# Tell drf-spectacular which serializer goes with each action
def get_serializer_class(self):
    if self.action == "create":
        return SecretPayloadSerializer  # ↩ POST body
    return SecretSerializer  # ↩ list / retrieve


# ----------------------------------------------------------------------------------------
# Secret Records and Serializers
# ----------------------------------------------------------------------------------------


class SecretRecord:
    def __init__(self, name, namespace, secret_type, data_keys, creation_timestamp):
        self.name = name
        self.namespace = namespace
        self.type = secret_type
        self.data_keys = data_keys  # List of keys in the secret data (without values for security)
        self.creation_timestamp = creation_timestamp.strftime("%Y-%m-%d %I:%M %p %Z") if creation_timestamp else None


class SecretSerializer(serializers.Serializer):
    """
    Serializer for secret metadata. Secret values are never exposed for security reasons.
    """

    name = serializers.CharField(help_text="Secret name")
    namespace = serializers.CharField(help_text="Kubernetes namespace")
    type = serializers.CharField(help_text="Secret type (Opaque, kubernetes.io/dockerconfigjson, etc.)")
    data_keys = serializers.ListField(help_text="List of data keys (values not exposed)")
    creation_timestamp = serializers.CharField(help_text="Creation timestamp")

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------
# Nested Serializers for Payload Structure
# ----------------------------------------------------------------------------------------


class OpaqueSecretDataSerializer(serializers.Serializer):
    """Data structure for opaque secrets - flexible key/value pairs"""

    class Meta:
        # Allow any additional fields for flexibility
        extra_kwargs = {"allow_null": True}

    def to_internal_value(self, data):
        # Accept any dictionary structure for opaque secrets
        if not isinstance(data, dict):
            raise serializers.ValidationError("Data must be a dictionary of key-value pairs")
        return data


class ContainerRegistryDataSerializer(serializers.Serializer):
    """Data structure for container registry secrets"""

    registry_server = serializers.CharField(help_text="Container registry server URL (e.g., 'my-registry.com')")
    username = serializers.CharField(help_text="Registry username")
    password = serializers.CharField(help_text="Registry password")
    email = serializers.EmailField(help_text="Email address for registry authentication")


class SecretOperationSerializer(serializers.Serializer):
    """Individual secret operation within the batch payload"""

    name = serializers.CharField(help_text="Name of the secret in Kubernetes")
    action = serializers.ChoiceField(
        choices=["create", "update", "delete"], help_text="Operation to perform: create, update, or delete"
    )
    # Required for create/update only; the JSON schema forbids `type` on delete,
    # so make it optional here and enforce presence-on-create/update in validate().
    type = serializers.ChoiceField(
        choices=["opaque", "container_registry"],
        required=False,
        help_text=(
            "Type of secret: opaque (general key/value) or container_registry. "
            "Required for create/update; forbidden on delete."
        ),
    )
    namespace = serializers.CharField(default="default", help_text="Kubernetes namespace (defaults to 'default')")
    data = serializers.JSONField(
        required=False,
        help_text=(
            "Secret data - structure depends on type. For opaque: any key/value pairs. "
            "For container_registry: registry_server, username, password, email"
        ),
    )

    def validate(self, attrs):
        action = attrs.get("action")
        data = attrs.get("data")
        secret_type = attrs.get("type")

        # Type is required for create/update; the JSON schema forbids it on delete.
        if action in ["create", "update"] and not secret_type:
            raise serializers.ValidationError("'type' is required for create and update operations")

        # Data is required for create and update operations
        if action in ["create", "update"] and not data:
            raise serializers.ValidationError("Data is required for create and update operations")

        # Validate container registry data structure
        if action in ["create", "update"] and secret_type == "container_registry":  # noqa: S105 — string compare, not a credential
            try:
                ContainerRegistryDataSerializer(data=data).is_valid(raise_exception=True)
            except serializers.ValidationError as e:
                raise serializers.ValidationError(f"Invalid container registry data: {e}") from e

        return attrs


# ----------------------------------------------------------------------------------------


class SecretValidationErrorSerializer(serializers.Serializer):
    """Serializer for validation error responses"""

    detail = serializers.CharField()
    errors = serializers.DictField()


@extend_schema_serializer(examples=[CREATE_OPAQUE_EXAMPLE, CREATE_REGISTRY_EXAMPLE, BATCH_OPS_EXAMPLE_REQUEST])
class SecretPayloadSerializer(serializers.Serializer):
    """
    Serializer for batch secret operations payload.
    """

    secrets_payload = serializers.ListField(
        child=SecretOperationSerializer(), help_text="Array of secret operations to perform in batch", allow_empty=False
    )

    def validate(self, attrs):
        # Validate each secret operation against the schema
        try:
            schema = JsonUtil.get_secrets_payload_from_secrets_schema()
            secrets_payload = attrs.get("secrets_payload", [])

            for secret_operation in secrets_payload:
                JsonUtil.validate_json_schema(instance=secret_operation, schema=schema)

        except RecipeSchemaValidationError as e:
            raise serializers.ValidationError(f"Schema validation error: {str(e)}") from e
        except Exception as e:
            raise serializers.ValidationError(f"Validation error: {str(e)}") from e

        return attrs

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------
# SecretsViewSet
# ----------------------------------------------------------------------------------------


class SecretsViewSet(ViewSet):
    """
    Secrets API for AI Blueprints - Store and manage confidential access credentials.

    Supports two types of secrets:
    - `opaque`: General secrets (API keys, tokens, etc.) with custom key/value pairs
    - `container_registry`: Structured secrets for private container registry access

    Features:
    - List secrets (metadata only, values not exposed)
    - Batch create/update/delete operations
    - Integration with Blueprint recipes via environment variables
    - Secure Kubernetes-native secret storage
    """

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        """Tell drf-spectacular which serializer goes with each action"""
        if self.action == "create":
            return SecretPayloadSerializer  # ↩ POST body
        return SecretSerializer  # ↩ list / retrieve

    @extend_schema(
        operation_id="secrets_list",
        summary="List secrets in a namespace",
        description="List all secrets in a namespace with metadata only (secret values are not exposed). Use this endpoint to: See available secrets for Blueprint recipes, Check secret types (opaque vs container_registry), verify secret existence before referencing in deployments",  # noqa: E501
        parameters=[
            OpenApiParameter(
                name="namespace",
                description="Kubernetes namespace to list secrets from (defaults to `default`)",
                required=False,
                type=OpenApiTypes.STR,
                location=OpenApiParameter.QUERY,
            )
        ],
        responses=SecretSerializer(many=True),
    )
    @performance(label="SecretsViewSet.list", log_info=True, emit_metric=True)
    def list(self, request):
        """
        List all secrets in the specified namespace with metadata only.
        Secret values are never exposed for security reasons.
        """
        try:
            namespace = request.query_params.get("namespace", "default")
            secrets = KubernetesDao.list_secrets(namespace=namespace)

            responses = []
            for secret in secrets:
                data_keys = list(secret.data.keys()) if secret.data else []
                record = SecretRecord(
                    name=secret.metadata.name,
                    namespace=secret.metadata.namespace,
                    secret_type=secret.type,
                    data_keys=data_keys,
                    creation_timestamp=secret.metadata.creation_timestamp,
                )
                responses.append(record)

            serializer = SecretSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @extend_schema(
        operation_id="secrets_retrieve",
        summary="Retrieve a single secret (metadata only)",
        description=(
            "Retrieve metadata for a specific secret by name. Secret values are never exposed. "
            "Useful for verifying secret structure before referencing in Blueprint recipes."
        ),
        parameters=[
            OpenApiParameter(
                name="pk",
                description=(
                    'Secret identifier in format "namespace:name" or just "name" (defaults to default namespace)'
                ),
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
            ),
            OpenApiParameter(
                name="id",
                description="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
            ),
        ],
        responses=SecretSerializer,
    )
    @performance(label="SecretsViewSet.retrieve", log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):
        """
        Retrieve metadata for a specific secret. Values are never exposed for security.

        Args:
            pk: Secret identifier in format "namespace:name" or just "name"
        """
        try:
            if ":" in pk:
                namespace, name = pk.split(":", 1)
            else:
                namespace = request.query_params.get("namespace", "default")
                name = pk

            secret = KubernetesDao.get_secret(name=name, namespace=namespace)

            data_keys = list(secret.data.keys()) if secret.data else []
            record = SecretRecord(
                name=secret.metadata.name,
                namespace=secret.metadata.namespace,
                secret_type=secret.type,
                data_keys=data_keys,
                creation_timestamp=secret.metadata.creation_timestamp,
            )

            serializer = SecretSerializer(record)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except ApiException as e:
            if e.status == 404:
                logger.warning(f"Secret not found: {name} in namespace {namespace}")
                return Response(status=status.HTTP_404_NOT_FOUND)
            else:
                logger.exception(e)
                return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # Define inline serializer for the response shape
    ResultSerializer = inline_serializer(
        name="SecretOperationResult",
        fields={
            "operations_processed": serializers.IntegerField(
                help_text="Total number of operations processed in the batch"
            ),
            "results": serializers.ListField(
                child=serializers.DictField(),
                help_text=(
                    "Array of operation results with status, action, name, namespace, and message for each secret"
                ),
            ),
        },
    )

    @extend_schema(
        operation_id="secrets_mutate",
        summary="Atomically create / update / delete multiple secrets",
        description="Processes a list of secret operations and returns per-item results.",
        request=SecretPayloadSerializer,
        examples=[BATCH_OPS_EXAMPLE_REQUEST],
        responses={
            200: OpenApiResponse(
                response=ResultSerializer, description="Per-item outcome", examples=[BATCH_OPS_SUCCESS_EXAMPLE_RESPONSE]
            ),
            400: OpenApiResponse(
                response=SecretValidationErrorSerializer,
                description="Schema validation error",
                examples=[VALIDATION_EXAMPLE, REGISTRY_VALIDATION_EXAMPLE],
            ),
        },
    )
    @performance(label="SecretsViewSet.create", log_info=True, emit_metric=True)
    def create(self, request):
        """
        Process batch secret operations with schema validation and detailed status reporting.

        Supports create/update/delete operations on both opaque and container_registry secrets.
        Each operation in the batch is processed independently with individual status tracking.
        """
        try:
            serializer = SecretPayloadSerializer(data=request.data)

            if serializer.is_valid():
                validated_data = serializer.validated_data
                secrets_payload = validated_data.get("secrets_payload", [])

                results = []

                for secret_operation in secrets_payload:
                    action = secret_operation.get("action")
                    name = secret_operation.get("name")
                    namespace = secret_operation.get("namespace", "default")

                    try:
                        if action == "create":
                            self._create_secret(secret_operation, namespace)
                            results.append(
                                {
                                    "action": "create",
                                    "name": name,
                                    "namespace": namespace,
                                    "status": "success",
                                    "message": f"Secret '{name}' created successfully",
                                }
                            )

                        elif action == "update":
                            self._update_secret(secret_operation, namespace)
                            results.append(
                                {
                                    "action": "update",
                                    "name": name,
                                    "namespace": namespace,
                                    "status": "success",
                                    "message": f"Secret '{name}' updated successfully",
                                }
                            )

                        elif action == "delete":
                            self._delete_secret(secret_operation, namespace)
                            results.append(
                                {
                                    "action": "delete",
                                    "name": name,
                                    "namespace": namespace,
                                    "status": "success",
                                    "message": f"Secret '{name}' deleted successfully",
                                }
                            )

                    except ApiException as e:
                        error_msg = f"Failed to {action} secret '{name}': {e.reason}"
                        logger.warning(error_msg)
                        results.append(
                            {
                                "action": action,
                                "name": name,
                                "namespace": namespace,
                                "status": "error",
                                "message": error_msg,
                            }
                        )

                    except Exception as e:
                        error_msg = f"Failed to {action} secret '{name}': {str(e)}"
                        logger.exception(e)
                        results.append(
                            {
                                "action": action,
                                "name": name,
                                "namespace": namespace,
                                "status": "error",
                                "message": error_msg,
                            }
                        )

                return Response(
                    {"operations_processed": len(secrets_payload), "results": results}, status=status.HTTP_200_OK
                )

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _create_secret(self, secret_operation, namespace):
        """Create a secret based on the operation data"""
        name = secret_operation.get("name")
        secret_type = secret_operation.get("type")
        data = secret_operation.get("data")

        if secret_type == "container_registry":  # noqa: S105 — string compare, not a credential
            # Create container registry secret
            secret_body = self._create_container_registry_secret_body(name, data)
        else:  # opaque
            # Create opaque secret
            secret_body = V1Secret(metadata=V1ObjectMeta(name=name), type="Opaque", string_data=data)

        return KubernetesDao.create_secret(secret_body=secret_body, namespace=namespace)

    def _update_secret(self, secret_operation, namespace):
        """Update a secret based on the operation data"""
        name = secret_operation.get("name")
        secret_type = secret_operation.get("type")
        data = secret_operation.get("data")

        if secret_type == "container_registry":  # noqa: S105 — string compare, not a credential
            # Update container registry secret
            secret_body = self._create_container_registry_secret_body(name, data)
        else:  # opaque
            # Update opaque secret
            secret_body = V1Secret(metadata=V1ObjectMeta(name=name), type="Opaque", string_data=data)

        return KubernetesDao.update_secret(name=name, namespace=namespace, secret_body=secret_body)

    def _delete_secret(self, secret_operation, namespace):
        """Delete a secret based on the operation data"""
        name = secret_operation.get("name")
        return KubernetesDao.delete_secret(name=name, namespace=namespace)

    def _create_container_registry_secret_body(self, name, data):
        """Create a container registry secret body"""
        registry_server = data.get("registry_server")
        username = data.get("username")
        password = data.get("password")
        email = data.get("email")

        # Create Docker config
        docker_config = {
            "auths": {
                registry_server: {
                    "username": username,
                    "password": password,
                    "email": email,
                    "auth": base64.b64encode(f"{username}:{password}".encode()).decode(),
                }
            }
        }

        return V1Secret(
            metadata=V1ObjectMeta(name=name),
            type="kubernetes.io/dockerconfigjson",
            data={".dockerconfigjson": base64.b64encode(json.dumps(docker_config).encode()).decode()},
        )
