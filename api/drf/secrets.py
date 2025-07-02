import logging
import base64
import json

from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from kubernetes.client import V1Secret, V1ObjectMeta
from kubernetes.client.exceptions import ApiException

from api.sdk.k8s_dao import KubernetesDao
from utils import performance
from utils.utils_json import JsonUtil
from api.exceptions import RecipeSchemaValidationError

logger = logging.getLogger("drf")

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
    name = serializers.CharField()
    namespace = serializers.CharField()
    type = serializers.CharField()
    data_keys = serializers.ListField()
    creation_timestamp = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------

class SecretPayloadSerializer(serializers.Serializer):
    secrets_payload = serializers.ListField()

    def validate(self, attrs):
        # Validate each secret operation against the schema
        try:
            schema = JsonUtil.get_secrets_payload_from_secrets_schema()
            secrets_payload = attrs.get('secrets_payload', [])
            
            for secret_operation in secrets_payload:
                JsonUtil.validate_json_schema(instance=secret_operation, schema=schema)
                
        except RecipeSchemaValidationError as e:
            raise serializers.ValidationError(f"Schema validation error: {str(e)}")
        except Exception as e:
            raise serializers.ValidationError(f"Validation error: {str(e)}")
            
        return attrs

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------
# SecretsViewSet
# ----------------------------------------------------------------------------------------

class SecretsViewSet(ViewSet):
    
    permission_classes = [IsAuthenticated]

    @performance(label='SecretsViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):
        """
        List all secrets in the default namespace (or specified namespace via query param)
        """
        try:
            namespace = request.query_params.get('namespace', 'default')
            secrets = KubernetesDao.list_secrets(namespace=namespace)
            
            responses = []
            for secret in secrets:
                data_keys = list(secret.data.keys()) if secret.data else []
                record = SecretRecord(
                    name=secret.metadata.name,
                    namespace=secret.metadata.namespace,
                    secret_type=secret.type,
                    data_keys=data_keys,
                    creation_timestamp=secret.metadata.creation_timestamp
                )
                responses.append(record)

            serializer = SecretSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @performance(label='SecretsViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, secret_name=None):
        """
        Retrieve a specific secret by name. 
        secret_name should be in format "namespace:name" or just "name" (defaults to default namespace)
        """
        try:
            if ':' in secret_name:
                namespace, name = secret_name.split(':', 1)
            else:
                namespace = request.query_params.get('namespace', 'default')
                name = secret_name

            secret = KubernetesDao.get_secret(name=name, namespace=namespace)
            
            data_keys = list(secret.data.keys()) if secret.data else []
            record = SecretRecord(
                name=secret.metadata.name,
                namespace=secret.metadata.namespace,
                secret_type=secret.type,
                data_keys=data_keys,
                creation_timestamp=secret.metadata.creation_timestamp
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

    @performance(label='SecretsViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):
        """
        Process secret operations based on schema-validated payload.
        Handles create, update, and delete actions for secrets.
        """
        try:
            serializer = SecretPayloadSerializer(data=request.data)
            
            if serializer.is_valid():
                validated_data = serializer.validated_data
                secrets_payload = validated_data.get('secrets_payload', [])
                
                results = []
                
                for secret_operation in secrets_payload:
                    action = secret_operation.get('action')
                    name = secret_operation.get('name')
                    namespace = secret_operation.get('namespace', 'default')
                    
                    try:
                        if action == 'create':
                            result = self._create_secret(secret_operation, namespace)
                            results.append({
                                'action': 'create',
                                'name': name,
                                'namespace': namespace,
                                'status': 'success',
                                'message': f"Secret '{name}' created successfully"
                            })
                            
                        elif action == 'update':
                            result = self._update_secret(secret_operation, namespace)
                            results.append({
                                'action': 'update',
                                'name': name,
                                'namespace': namespace,
                                'status': 'success',
                                'message': f"Secret '{name}' updated successfully"
                            })
                            
                        elif action == 'delete':
                            result = self._delete_secret(secret_operation, namespace)
                            results.append({
                                'action': 'delete',
                                'name': name,
                                'namespace': namespace,
                                'status': 'success',
                                'message': f"Secret '{name}' deleted successfully"
                            })
                            
                    except ApiException as e:
                        error_msg = f"Failed to {action} secret '{name}': {e.reason}"
                        logger.warning(error_msg)
                        results.append({
                            'action': action,
                            'name': name,
                            'namespace': namespace,
                            'status': 'error',
                            'message': error_msg
                        })
                        
                    except Exception as e:
                        error_msg = f"Failed to {action} secret '{name}': {str(e)}"
                        logger.exception(e)
                        results.append({
                            'action': action,
                            'name': name,
                            'namespace': namespace,
                            'status': 'error',
                            'message': error_msg
                        })

                return Response({
                    'operations_processed': len(secrets_payload),
                    'results': results
                }, status=status.HTTP_200_OK)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _create_secret(self, secret_operation, namespace):
        """Create a secret based on the operation data"""
        name = secret_operation.get('name')
        secret_type = secret_operation.get('type')
        data = secret_operation.get('data')
        
        if secret_type == 'container_registry':
            # Create container registry secret
            secret_body = self._create_container_registry_secret_body(name, data)
        else:  # opaque
            # Create opaque secret
            secret_body = V1Secret(
                metadata=V1ObjectMeta(name=name),
                type="Opaque",
                string_data=data
            )
        
        return KubernetesDao.create_secret(secret_body=secret_body, namespace=namespace)

    def _update_secret(self, secret_operation, namespace):
        """Update a secret based on the operation data"""
        name = secret_operation.get('name')
        secret_type = secret_operation.get('type')
        data = secret_operation.get('data')
        
        if secret_type == 'container_registry':
            # Update container registry secret
            secret_body = self._create_container_registry_secret_body(name, data)
        else:  # opaque
            # Update opaque secret
            secret_body = V1Secret(
                metadata=V1ObjectMeta(name=name),
                type="Opaque",
                string_data=data
            )
        
        return KubernetesDao.update_secret(name=name, namespace=namespace, secret_body=secret_body)

    def _delete_secret(self, secret_operation, namespace):
        """Delete a secret based on the operation data"""
        name = secret_operation.get('name')
        return KubernetesDao.delete_secret(name=name, namespace=namespace)

    def _create_container_registry_secret_body(self, name, data):
        """Create a container registry secret body"""
        registry_server = data.get('registry_server')
        username = data.get('username')
        password = data.get('password')
        email = data.get('email')
        
        # Create Docker config
        docker_config = {
            "auths": {
                registry_server: {
                    "username": username,
                    "password": password,
                    "email": email,
                    "auth": base64.b64encode(f"{username}:{password}".encode()).decode()
                }
            }
        }
        
        return V1Secret(
            metadata=V1ObjectMeta(name=name),
            type="kubernetes.io/dockerconfigjson",
            data={".dockerconfigjson": base64.b64encode(json.dumps(docker_config).encode()).decode()}
        ) 