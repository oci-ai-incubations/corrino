import logging
import base64
import json
import pathlib

from django import db
from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated

from api.control_plane.digest import Digest
from api.control_plane.manager import ControlPlaneManager
from api.control_plane.validator import ApiContractValidator
from api.exceptions import RecipeSchemaValidationError
from api.models.deployment import Deployment
from utils import performance, JsonUtil, CmdUtil

# drf-spectacular imports
from drf_spectacular.utils import (
    extend_schema,
    extend_schema_serializer,
    inline_serializer,
    OpenApiParameter,
    OpenApiTypes,
    OpenApiExample,
    OpenApiResponse,
    OpenApiRequest,
)

logger = logging.getLogger("drf")

# ----------------------------------------------------------------------------------------
# Load JSON Schema directly
# ----------------------------------------------------------------------------------------

def load_combined_schema():
    """Load the combined JSON schema for deployment validation"""
    schema_path = pathlib.Path(__file__).parent.parent / "json_schema" / "combined_schema.json"
    with open(schema_path) as f:
        return json.load(f)

COMBINED_SCHEMA = load_combined_schema()

# ----------------------------------------------------------------------------------------
# Examples for drf-spectacular documentation
# ----------------------------------------------------------------------------------------

SERVICE_EXAMPLE = OpenApiExample(
    "Simple service deployment",
    summary="Deploy a simple web service",
    value={
        "recipe_id": "echo-service",
        "recipe_mode": "service",
        "deployment_name": "my-echo-service",
        "recipe_image_uri": "hashicorp/http-echo",
        "recipe_container_command_args": ["-text=hello world"],
        "recipe_container_port": "5678",
        "recipe_node_shape": "VM.Standard2.1",
        "recipe_node_pool_size": 1
    },
    request_only=True
)

JOB_EXAMPLE = OpenApiExample(
    "Machine Learning job",
    summary="Deploy a GPU-based ML training job",
    value={
        "recipe_id": "ml-training",
        "recipe_mode": "job",
        "deployment_name": "model-training",
        "recipe_image_uri": "tensorflow/tensorflow:latest-gpu",
        "recipe_container_command": ["/bin/sh", "-c"],
        "recipe_container_command_args": ["python train.py --epochs 10"],
        "recipe_node_shape": "VM.GPU.A10.2",
        "recipe_node_pool_size": 1,
        "recipe_nvidia_gpu_count": 2,
        "recipe_replica_count": 1,
        "recipe_container_memory_size": 400,
        "input_object_storage": [
            {
                "bucket_name": "training-data",
                "mount_location": "/data",
                "volume_size_in_gbs": 100
            }
        ],
        "output_object_storage": [
            {
                "bucket_name": "model-outputs",
                "mount_location": "/output",
                "volume_size_in_gbs": 50
            }
        ]
    },
    request_only=True
)

SHARED_POOL_EXAMPLE = OpenApiExample(
    "Shared node pool",
    summary="Create a shared node pool for multiple deployments",
    value={
        "deployment_name": "shared-pool-gpu",
        "recipe_mode": "shared_node_pool", 
        "shared_node_pool_size": 3,
        "shared_node_pool_shape": "VM.GPU.A10.1",
        "shared_node_pool_selector": "gpu-pool"
    },
    request_only=True
)

DEPLOYMENT_GROUP_EXAMPLE = OpenApiExample(
    "Multi-service deployment group",
    summary="Deploy multiple interconnected services",
    value={
        "deployment_group": {
            "name": "llama-stack",
            "deployments": [
                {
                    "name": "database",
                    "recipe": {
                        "recipe_id": "postgres",
                        "deployment_name": "postgres-db",
                        "recipe_mode": "service",
                        "recipe_image_uri": "postgres:latest",
                        "recipe_container_port": "5432",
                        "recipe_node_shape": "VM.Standard.E4.Flex",
                        "recipe_flex_shape_ocpu_count": 2,
                        "recipe_flex_shape_memory_size_in_gbs": 16,
                        "recipe_container_env": [
                            {"key": "POSTGRES_USER", "value": "admin"},
                            {"key": "POSTGRES_PASSWORD", "value": "secretpass"},
                            {"key": "POSTGRES_DB", "value": "appdb"}
                        ]
                    },
                    "exports": ["internal_dns_name"]
                },
                {
                    "name": "api-server",
                    "recipe": {
                        "recipe_id": "api-service",
                        "deployment_name": "api-server",
                        "recipe_mode": "service",
                        "recipe_image_uri": "my-app:latest",
                        "recipe_container_port": "8000",
                        "recipe_node_shape": "VM.Standard.E4.Flex",
                        "recipe_flex_shape_ocpu_count": 4,
                        "recipe_flex_shape_memory_size_in_gbs": 32,
                        "recipe_container_env": [
                            {"key": "DATABASE_URL", "value": "postgresql://admin:secretpass@${database.internal_dns_name}:5432/appdb"}
                        ]
                    },
                    "depends_on": ["database"],
                    "exports": ["service_url"]
                }
            ]
        }
    },
    request_only=True
)

VALIDATION_ERROR_EXAMPLE = OpenApiExample(
    "Validation error",
    summary="Schema validation failed",
    value={
        "errors": [
            {
                "field": "recipe_mode",
                "message": "This field is required"
            },
            {
                "field": "deployment_name", 
                "message": "This field is required"
            }
        ]
    },
    response_only=True
)

SUCCESS_RESPONSE_EXAMPLE = OpenApiExample(
    "Successful deployment creation",
    summary="Deployment created successfully",
    value=[
        {
            "mode": "service",
            "recipe_id": "echo-service",
            "deployment_uuid": "abc123-def456-ghi789",
            "deployment_name": "my-echo-service",
            "deployment_status": "creating",
            "deployment_directive": "commission",
            "creation_date": "2024-01-15 10:30 AM UTC"
        }
    ],
    response_only=True
)

DEPLOYMENT_GROUP_RETRIEVAL_EXAMPLE = OpenApiExample(
    "Successful retrieval of deployment groups' details",
    summary="Deployment groups' successful retrieval example",
    value=[
                {
            "deployment_group_id": "5259889475aefc73be996b16cd65559e",
            "deployment_group_name": "group8",
            "creation_date": "2025-08-07 11:22 AM UTC",
            "deployments": [
            {
                "mode": "service",
                "recipe_id": "llamastack_app",
                "creation_date": "2025-08-07 11:22 AM UTC",
                "deployment_uuid": "112dd7fa68bd889544badbded97155fe",
                "deployment_name": "llamastack_app-group8",
                "sub_deployment_name": "llamastack_app",
                "deployment_status": "scheduled",
                "deployment_directive": "commission"
            },
            {
                "mode": "service",
                "recipe_id": "jaeger",
                "creation_date": "2025-08-07 11:22 AM UTC",
                "deployment_uuid": "18a168c9160bac65cb8bb6020e24f8b8",
                "deployment_name": "jaeger-group8",
                "sub_deployment_name": "jaeger",
                "deployment_status": "active",
                "deployment_directive": "commission"
            },
            {
                "mode": "service",
                "recipe_id": "llm_inference_nvidia",
                "creation_date": "2025-08-07 11:22 AM UTC",
                "deployment_uuid": "61f63aba53ebaa9dae058b7712e362d9",
                "deployment_name": "vllm-group8",
                "sub_deployment_name": "vllm",
                "deployment_status": "active",
                "deployment_directive": "commission"
            },
            {
                "mode": "service",
                "recipe_id": "chromadb",
                "creation_date": "2025-08-07 11:22 AM UTC",
                "deployment_uuid": "fe6c42387b46472dbf64579cd99b6b9f",
                "deployment_name": "chroma-group8",
                "sub_deployment_name": "chroma",
                "deployment_status": "active",
                "deployment_directive": "commission"
            },
            {
                "mode": "service",
                "recipe_id": "postgres",
                "creation_date": "2025-08-07 11:22 AM UTC",
                "deployment_uuid": "e56a8e8c109b4cff1c6a19eacb4521df",
                "deployment_name": "postgres-group8",
                "sub_deployment_name": "postgres",
                "deployment_status": "active",
                "deployment_directive": "commission"
            }
            ]
        },
        {
            "deployment_group_id": "25e1be3b431e4fc9a82a0094cd35eb24",
            "deployment_group_name": "llama-stack",
            "creation_date": "2025-08-07 09:00 AM UTC",
            "deployments": [
            {
                "mode": "service",
                "recipe_id": "api-service",
                "creation_date": "2025-08-07 09:00 AM UTC",
                "deployment_uuid": "e3d7eeb8f4a486640d084590fa58f089",
                "deployment_name": "api-server-llama-stack",
                "sub_deployment_name": "api-server",
                "deployment_status": "monitoring",
                "deployment_directive": "commission"
            },
            {
                "mode": "service",
                "recipe_id": "postgres",
                "creation_date": "2025-08-07 09:00 AM UTC",
                "deployment_uuid": "bc36c4bf7a0c7d5deea97dfc0f029050",
                "deployment_name": "postgres-db-llama-stack",
                "sub_deployment_name": "database",
                "deployment_status": "monitoring",
                "deployment_directive": "commission"
            }
            ]
        }
    ],
    response_only=True
)

DEPLOYMENT_GROUP_RETRIEVAL_UUID_EXAMPLE = OpenApiExample(
    "Successful uuid deployment group retrieval",
    summary="UUID Deployment group's successful retrieval example",
    value=[
        {
            "deployment_group_id": "25e1be3b431e4fc9a82a0094cd35eb24",
            "deployment_group_name": "llama-stack",
            "creation_date": "2025-08-07 09:00 AM UTC",
            "deployments": [
            {
                "mode": "service",
                "recipe_id": "api-service",
                "creation_date": "2025-08-07 09:00 AM UTC",
                "deployment_uuid": "e3d7eeb8f4a486640d084590fa58f089",
                "deployment_name": "api-server-llama-stack",
                "sub_deployment_name": "api-server",
                "deployment_status": "monitoring",
                "deployment_directive": "commission"
            },
            {
                "mode": "service",
                "recipe_id": "postgres",
                "creation_date": "2025-08-07 09:00 AM UTC",
                "deployment_uuid": "bc36c4bf7a0c7d5deea97dfc0f029050",
                "deployment_name": "postgres-db-llama-stack",
                "sub_deployment_name": "database",
                "deployment_status": "monitoring",
                "deployment_directive": "commission"
            }
            ]
        }
    ],
    response_only=True
)

SUCCESS_RETRIEVAL_LOGS_EXAMPLE= OpenApiExample(
    "Successful all logs retrieval example",
    value= [
        {
                "uuid": "205839de475b9c59032c6d69db65f041",
                "logs": [
                {
                    "ts": "2025-07-25 18:50:10.025262",
                    "msg": "Node Pool / recipe is managing its own VM.Standard2.1 dedicated pool"
                },
                {
                    "ts": "2025-07-25 18:50:10.025354",
                    "msg": "Directive / commission / accepted"
                },
                {
                    "ts": "2025-07-25 18:50:10.025377",
                    "msg": "Command / initializing"
                },
                {
                    "ts": "2025-07-25 18:50:10.025385",
                    "msg": "Canonical / name assignment / my-echo-service"
                }
                ]
        },
        {
                "uuid": "fd9b0714b5ba54ed7e09a07c31a8bd6b",
                "logs": [
                {
                    "ts": "2025-07-25 19:21:58.929421",
                    "msg": "Node Pool / recipe is managing its own VM.Standard2.1 dedicated pool"
                },
                {
                    "ts": "2025-07-25 19:21:58.929572",
                    "msg": "Directive / commission / accepted"
                },
                {
                    "ts": "2025-07-25 19:21:58.929621",
                    "msg": "Command / initializing"
                },
                {
                    "ts": "2025-07-25 19:21:58.929635",
                    "msg": "Canonical / name assignment / my-echo-service-1"
                },
                {
                    "ts": "2025-07-25 19:22:23.268793",
                    "msg": "Node Pool / availability domain nominee / TrcQ:EU-FRANKFURT-1-AD-1"
                }
                ]
        },
        {
                "uuid": "0b8854ad38f0a6c65807928d28195609",
                "logs": [
                {
                    "ts": "2025-07-24 21:33:39.962866",
                    "msg": "Node Pool / recipe is managing its own VM.GPU.A10.1 dedicated pool"
                },
                {
                    "ts": "2025-07-24 21:33:39.963002",
                    "msg": "Directive / commission / accepted"
                },
                {
                    "ts": "2025-07-24 21:33:39.963019",
                    "msg": "Command / initializing"
                },
                {
                    "ts": "2025-07-24 21:33:39.963026",
                    "msg": "Canonical / name assignment / t3"
                }
                ]
        }
    ],
    response_only=True
)

SUCCESS_RETRIEVAL_UUID_LOG_EXAMPLE= OpenApiExample(
    'Successful uuid log retrieval example',
    value= {
        "uuid": "205839de475b9c59032c6d69db65f041",
        "logs": [
        {
            "ts": "2025-07-25 18:50:10.025262",
            "msg": "Node Pool / recipe is managing its own VM.Standard2.1 dedicated pool"
        },
        {
            "ts": "2025-07-25 18:50:10.025354",
            "msg": "Directive / commission / accepted"
        },
        {
            "ts": "2025-07-25 18:50:10.025377",
            "msg": "Command / initializing"
        },
        {
            "ts": "2025-07-25 18:50:10.025385",
            "msg": "Canonical / name assignment / my-echo-service"
        }
        ]
    },
    response_only=True
)

# ----------------------------------------------------------------------------------------
# OpenApiRequest for deployment payload using the JSON schema directly
# ----------------------------------------------------------------------------------------

DEPLOYMENT_REQUEST = OpenApiRequest(
    request=COMBINED_SCHEMA,  # Use the JSON schema directly
    examples=[
        SERVICE_EXAMPLE,
        JOB_EXAMPLE,
        SHARED_POOL_EXAMPLE,
        DEPLOYMENT_GROUP_EXAMPLE
    ]
)

# ----------------------------------------------------------------------------------------
# Simple response serializers (keep these lean)  
# ----------------------------------------------------------------------------------------
class RecipeSerializer(serializers.Serializer):
    """Legacy recipe serializer - kept for backward compatibility"""

    def validate(self, attrs):
        return self.initial_data

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

class DeploymentValidationErrorSerializer(serializers.Serializer):
    """Serializer for deployment validation error responses"""
    errors = serializers.ListField(
        child=serializers.DictField(),
        help_text="List of validation errors",
        required=False
    )
    detail = serializers.CharField(help_text="Error detail message", required=False)

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------

STANDARD_DATE_FORMAT = "%Y-%m-%d %I:%M %p %Z"

class StatusRecord:

    def __init__(self, mode, recipe_id, deployment_uuid, deployment_name, deployment_status, deployment_directive, creation_date):
        self.mode = mode
        self.recipe_id = recipe_id
        self.creation_date = creation_date.strftime(STANDARD_DATE_FORMAT)
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status
        self.deployment_directive = deployment_directive

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')

class StatusSerializer(serializers.Serializer):

    mode = serializers.CharField()
    recipe_id = serializers.CharField()
    creation_date = serializers.CharField()
    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()
    deployment_directive = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentRecord:

    def __init__(self, mode, recipe_id, deployment_uuid, deployment_name, deployment_status, deployment_directive, creation_date):
        self.mode = mode
        self.recipe_id = recipe_id
        self.creation_date = creation_date.strftime(STANDARD_DATE_FORMAT)
        self.deployment_uuid = deployment_uuid
        self.deployment_name = deployment_name
        self.deployment_status = deployment_status
        self.deployment_directive = deployment_directive

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')

class DeploymentSerializer(serializers.Serializer):

    mode = serializers.CharField()
    recipe_id = serializers.CharField()
    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()
    deployment_directive = serializers.CharField()
    creation_date = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class UuidRecord:

    def __init__(self, deployment_uuid):
        self.deployment_uuid = deployment_uuid

    @classmethod
    def get_uuid(cls, validated_data: dict):
        return validated_data.get('deployment_uuid')


class UuidSerializer(serializers.Serializer):

    deployment_uuid = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class LogRecord:

    def __init__(self, uuid:str, logs: list):
        self.uuid = uuid
        self.logs = logs

class LogSerializer(serializers.Serializer):

    uuid = serializers.CharField(help_text="Universally Unique Identifier that is generated for each deployment.")
    logs = serializers.ListField(help_text="List of deployment logs providing deployment status and timestamps.")

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DigestRecord:

    def __init__(self, cmd: dict):

        self.digest = cmd


class DigestSerializer(serializers.Serializer):

    digest = serializers.JSONField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentGroupRecord:

    def __init__(self, deployment_group_id, deployment_group_name, creation_date, deployments):
        self.deployment_group_id = deployment_group_id
        self.deployment_group_name = deployment_group_name
        self.creation_date = creation_date
        self.deployments = deployments

class DeploymentGroupDetailsSerializer(serializers.Serializer):

    mode = serializers.CharField()
    recipe_id = serializers.CharField()
    creation_date = serializers.CharField()
    deployment_uuid = serializers.CharField()
    deployment_name = serializers.CharField()
    sub_deployment_name = serializers.CharField()
    deployment_status = serializers.CharField()
    deployment_directive = serializers.CharField()

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

class DeploymentGroupSerializer(serializers.Serializer):

    deployment_group_id = serializers.CharField()
    deployment_group_name = serializers.CharField()
    creation_date = serializers.CharField()
    deployments = serializers.ListField(child=DeploymentGroupDetailsSerializer())

    def update(self, instance, validated_data):
        pass

    def create(self, validated_data):
        pass

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

from rest_framework import viewsets


class DeploymentDBModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Deployment
        fields = ['id', 'state', 'uuid', 'command', 'created_at']


class DeploymentDBModelViewSet(viewsets.ReadOnlyModelViewSet):
    """
    This viewset automatically provides `list` and `retrieve` actions.
    """
    queryset = Deployment.objects.all()
    serializer_class = DeploymentDBModelSerializer

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentDigestViewSet(ViewSet):
    """
    API for getting the AI Blueprint digest details.

    Supports getting all the digests and deployment UUID specific digest. 
    """

    permission_classes = [IsAuthenticated]
    serializer_class = DigestSerializer

    @extend_schema(
        operation_id="digest_retrieve",
        summary="List of all digests' details",
        description="""**Retrieve the details of all digests including their deployment, recipe, log details etc.**""",
        responses={
            200: OpenApiResponse(description="Digests retrieved successfully"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["deployment_digests"]
    )
    @performance(label='DeploymentDigestViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_all_current_entries()

            responses = []
            for deployment in items:
                record = DigestRecord(deployment.command)
                responses.append(record)

            serializer = DigestSerializer(responses, many=True, context={'request': request})
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @extend_schema(
        operation_id="digest_uuid_retrieve",
        summary="Digest details for a particular deployment UUID",
        description="""**Retrieve all the digest logs for the specified deployment UUID.**""",
        parameters=[
            OpenApiParameter(
                name="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Deployment UUID"
            )
        ],
        responses={
            200: OpenApiResponse(description="Digest details for UUID retrieved successfully"),
            404: OpenApiResponse(description="Deployment not found"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["deployment_digests"]
    )
    @performance(label='DeploymentDigestViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):

        try:
            deployment = Deployment.objects.get(uuid=pk)
            record = DigestRecord(deployment.command)
            serializer = DigestSerializer(record, context={'request': request})

            return Response(serializer.data, status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentViewSet(ViewSet):
    """
    API for managing AI Blueprint deployments.
    
    Supports deploying individual workloads (services, jobs, shared node pools) 
    and complex multi-service deployment groups with dependencies.
    
    Features:
    - Individual deployments: services, jobs, shared node pools, team configurations
    - Deployment groups: multiple interconnected services deployed together
    - Full lifecycle management: create, monitor, undeploy
    - Integration with OCI infrastructure and Kubernetes
    """

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        """Tell drf-spectacular which serializer goes with each action"""
        if self.action == "list":
            return StatusSerializer
        return DeploymentSerializer

    @extend_schema(
        operation_id="deployment_list",
        summary="List all deployments",
        description="Retrieve a list of all current deployments with their status and metadata.",
        responses={
            200: StatusSerializer(many=True),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["Deployments"]
    )
    @performance(label='DeploymentViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_all_current_entries()

            responses = []
            for deployment in items:

                cmd = Digest(deployment.command)
                mode = cmd.get_recipe_mode()
                recipe_id = cmd.get_recipe_id()
                name = cmd.get_deployment_name()
                directive = cmd.get_directive()
                record = StatusRecord(mode=mode,
                                      recipe_id=recipe_id,
                                      deployment_uuid=deployment.uuid,
                                      deployment_name=name,
                                      deployment_status=str(deployment.state),
                                      deployment_directive=directive,
                                      creation_date=deployment.created_at)
                responses.append(record)

            serializer = StatusSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)


    @extend_schema(
        operation_id="deployment_retrieve",
        summary="Get deployment details",
        description="Retrieve detailed information about a specific deployment by its UUID.",
        parameters=[
            OpenApiParameter(
                name="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Deployment UUID"
            )
        ],
        responses={
            200: DeploymentSerializer,
            404: OpenApiResponse(description="Deployment not found"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["Deployments"]
    )
    @performance(label='DeploymentViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):

        try:
            deployment = Deployment.objects.get(uuid=pk)
            cmd = Digest(deployment.command)
            mode = cmd.get_recipe_mode()
            recipe_id = cmd.get_recipe_id()
            name =  cmd.get_deployment_name()
            directive = cmd.get_directive()
            record = DeploymentRecord(mode=mode,
                                      recipe_id=recipe_id,
                                      deployment_uuid=pk,
                                      deployment_name=name,
                                      deployment_status=str(deployment.state),
                                      deployment_directive=directive,
                                      creation_date=deployment.created_at)

            serializer = DeploymentSerializer(record)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @extend_schema(
        operation_id="deployment_create",
        summary="Create a new deployment",
        description="""
        Deploy AI workloads to OCI infrastructure using Kubernetes.
        
        This endpoint supports two types of deployments:
        
        **Individual Deployments:**
        - **Service**: Long-running applications with optional public endpoints
        - **Job**: Batch processing workloads that run to completion
        - **Shared Node Pool**: Reusable compute resources for multiple deployments
        - **Team**: Resource quota and access management configuration
        
        **Deployment Groups:**
        - Multiple interconnected services deployed together
        - Support for dependencies between services
        - Service discovery via exported DNS names and URLs
        - Coordinated deployment ordering
        
        All deployments are validated against the comprehensive JSON schema before creation.
        The response returns the updated list of all deployments.
        """,
        request=DEPLOYMENT_REQUEST,
        examples=[
            SERVICE_EXAMPLE,
            JOB_EXAMPLE, 
            SHARED_POOL_EXAMPLE,
            DEPLOYMENT_GROUP_EXAMPLE
        ],
        responses={
            200: OpenApiResponse(
                response=StatusSerializer(many=True),
                description="Deployment created successfully - returns updated deployment list",
                examples=[SUCCESS_RESPONSE_EXAMPLE]
            ),
            400: OpenApiResponse(
                response=DeploymentValidationErrorSerializer,
                description="Validation error - invalid deployment configuration",
                examples=[VALIDATION_ERROR_EXAMPLE]
            ),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["Deployments"]
    )
    @performance(label='DeploymentViewSet.create', log_info=True, emit_metric=True)
    def create(self, request):

        try:
            serializer = RecipeSerializer(data=request.data)

            if serializer.is_valid():

                v = ApiContractValidator()
                cmd = v.validate_recipe(serializer.validated_data)
                results = cmd.get_validation_data()

                if cmd.is_validation_errors_detected():
                    logger.debug(f"Validation errors: {results}")
                    return Response(status=status.HTTP_400_BAD_REQUEST, data=results)

                ControlPlaneManager.create_deployment(serializer.validated_data)
                return self.list(request)

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except RecipeSchemaValidationError as schema_error:
            logger.warning(schema_error)
            return Response(status=status.HTTP_400_BAD_REQUEST, data=str(schema_error))

        except db.utils.IntegrityError as ie:
            logger.warning(ie)
            return Response(status=status.HTTP_400_BAD_REQUEST, data=str(ie))

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # def update(self, request, pk=None):
    #
    #     return Response(status=status.HTTP_400_BAD_REQUEST)
    #
    # def partial_update(self, request, pk=None):
    #
    #     return Response(status=status.HTTP_400_BAD_REQUEST)

    @extend_schema(
        operation_id="deployment_destroy",
        summary="Delete a deployment",
        description="Permanently delete a deployment and all its associated resources.",
        parameters=[
            OpenApiParameter(
                name="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Deployment UUID to delete"
            )
        ],
        responses={
            200: OpenApiResponse(description="Deployment deleted successfully"),
            404: OpenApiResponse(description="Deployment not found"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["Deployments"]
    )
    @performance(label='DeploymentViewSet.destroy', log_info=True, emit_metric=True)
    def destroy(self, request, pk=None):

        try:
            ControlPlaneManager.delete_deployment(uuid=pk)
            return Response(status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentLogsViewSet(ViewSet):
    """
    API for getting the AI Blueprint deployment logs.

    Supports getting all the deployment logs and deployment UUID specific logs. 
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = LogSerializer

    @extend_schema(
        operation_id="deployment_logs_retrieve",
        summary="List of all deployments logs",
        description="""**Retrieve a list of all deployments logs with their description and timestamp.**""",
        responses={
            200: OpenApiResponse(response=LogSerializer, description="Deployment logs retrieved successfully", examples=[SUCCESS_RETRIEVAL_LOGS_EXAMPLE]),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["deployments_logs"]
    )
    @performance(label='DeploymentLogsViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):

        try:
            items = Deployment.get_all_current_entries()

            responses = []
            for deployment in items:
                record = self.build_log_record(deployment=deployment)
                responses.append(record)

            serializer = LogSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    @extend_schema(
        operation_id="deployment_logs_uuid_retrieve",
        summary="List of deployments logs for a particular deployment UUID",
        description="""**Retrieve a list of all the deployments logs for the specified deployment UUID.**""",
        parameters=[
            OpenApiParameter(
                name="id",
                type=OpenApiTypes.STR,
                location=OpenApiParameter.PATH,
                description="Deployment UUID"
            )
        ],
        responses={
            200: OpenApiResponse(response=LogSerializer, description="Deployment logs for UUID retrieved successfully", examples=[SUCCESS_RETRIEVAL_UUID_LOG_EXAMPLE]),
            404: OpenApiResponse(description="Deployment not found"),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["deployments_logs"]
    )
    @performance(label='DeploymentLogsViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):

        try:
            deployment = Deployment.objects.get(uuid=pk)
            serializer = LogSerializer(self.build_log_record(deployment))
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Deployment.DoesNotExist as dne:
            logger.warning(dne)
            return Response(status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def build_log_record(self, deployment):
        logs = deployment.command.get('log')
        return LogRecord(uuid=deployment.uuid, logs=logs)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

class DeploymentGroupsViewSet(ViewSet):
    """
    API for getting the AI Blueprint deployment group details.

    Supports getting the details of all the deployment groups and UUID specific details. 
    """

    permission_classes = [IsAuthenticated]
    serializer_class = DeploymentGroupSerializer

    @extend_schema(
        operation_id="deployment_groups_retrieve",
        summary="List of all deployment groups' details",
        description="""**Retrieve the details of all deployment groups including their deployments, id, name, creation date etc.**""",
        responses={
            200: OpenApiResponse(response=DeploymentGroupSerializer, description="Deployment groups' details retrieved successfully", examples=[DEPLOYMENT_GROUP_RETRIEVAL_EXAMPLE]),
            500: OpenApiResponse(description="Internal server error")
        },
        tags=["deployment_groups"]
    )
    @performance(label='DeploymentGroupsViewSet.list', log_info=True, emit_metric=True)
    def list(self, request):
        """
        List all deployment groups with their detailed deployment information.
        """
        try:
            # Get all deployments that are part of deployment groups
            all_deployments = Deployment.get_all_current_entries()
            deployment_groups = {}

            for deployment in all_deployments:
                cmd = Digest(deployment.command)
                deployment_group_id = cmd.get_data('deployment_group_id')
                
                if deployment_group_id:
                    # This deployment is part of a deployment group
                    if deployment_group_id not in deployment_groups:
                        deployment_groups[deployment_group_id] = {
                            'deployment_group_name': cmd.get_deployment_group_name(),
                            'deployments': [],
                            'creation_dates': []
                        }
                    
                    # Create detailed deployment info
                    deployment_info = {
                        'mode': cmd.get_recipe_mode(),
                        'recipe_id': cmd.get_recipe_id(),
                        'creation_date': deployment.created_at.strftime(STANDARD_DATE_FORMAT),
                        'deployment_uuid': deployment.uuid,
                        'deployment_name': cmd.get_deployment_name(),
                        'sub_deployment_name': cmd.get_sub_deployment_name(),
                        'deployment_status': str(deployment.state),
                        'deployment_directive': cmd.get_directive()
                    }
                    
                    deployment_groups[deployment_group_id]['deployments'].append(deployment_info)
                    deployment_groups[deployment_group_id]['creation_dates'].append(deployment.created_at)

            # Create response records
            responses = []
            for group_id, group_data in deployment_groups.items():
                # Sort deployments by creation_date for consistency
                deployments = sorted(group_data['deployments'], key=lambda x: x['creation_date'])
                
                # Find the earliest creation_date for the deployment group
                earliest_date = min(group_data['creation_dates'])
                group_creation_date = earliest_date.strftime(STANDARD_DATE_FORMAT)
                
                record = DeploymentGroupRecord(
                    deployment_group_id=group_id,
                    deployment_group_name=group_data['deployment_group_name'],
                    creation_date=group_creation_date,
                    deployments=deployments
                )
                record._earliest_date = earliest_date  # Store for sorting
                responses.append(record)

            # Sort deployment groups by creation_date descending (youngest to oldest)
            responses.sort(key=lambda x: x._earliest_date, reverse=True)

            serializer = DeploymentGroupSerializer(responses, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @extend_schema(
            operation_id="deployment_group_uuid_retrieve",
            summary="Deployment group details for a particular deployment group UUID",
            description="""**Retrieve the details logs for the specified deployment group UUID.**""",
            parameters=[
                OpenApiParameter(
                    name="id",
                    type=OpenApiTypes.STR,
                    location=OpenApiParameter.PATH,
                    description="Deployment group UUID"
                )
            ],
            responses={
                200: OpenApiResponse(response=DeploymentGroupSerializer, description="Deployment group details for UUID retrieved successfully", examples=[DEPLOYMENT_GROUP_RETRIEVAL_UUID_EXAMPLE]),
                404: OpenApiResponse(description="Deployment group not found"),
                500: OpenApiResponse(description="Internal server error")
            },
            tags=["deployment_groups"]
        )
    @performance(label='DeploymentGroupsViewSet.retrieve', log_info=True, emit_metric=True)
    def retrieve(self, request, pk=None):
        """
        Get details for a specific deployment group.
        """
        try:
            # Get all deployments in the specified deployment group
            all_deployments = Deployment.get_all_current_entries()
            group_deployments = []
            deployment_group_name = None
            creation_dates = []

            for deployment in all_deployments:
                cmd = Digest(deployment.command)
                deployment_group_id = cmd.get_data('deployment_group_id')
                
                if deployment_group_id == pk:
                    if deployment_group_name is None:
                        deployment_group_name = cmd.get_deployment_group_name()
                    
                    # Create detailed deployment info
                    deployment_info = {
                        'mode': cmd.get_recipe_mode(),
                        'recipe_id': cmd.get_recipe_id(),
                        'creation_date': deployment.created_at.strftime(STANDARD_DATE_FORMAT),
                        'deployment_uuid': deployment.uuid,
                        'deployment_name': cmd.get_deployment_name(),
                        'sub_deployment_name': cmd.get_sub_deployment_name(),
                        'deployment_status': str(deployment.state),
                        'deployment_directive': cmd.get_directive()
                    }
                    
                    group_deployments.append(deployment_info)
                    creation_dates.append(deployment.created_at)

            if not group_deployments:
                return Response(status=status.HTTP_404_NOT_FOUND)

            # Sort deployments by creation_date for consistency
            group_deployments.sort(key=lambda x: x['creation_date'])
            
            # Find the earliest creation_date for the deployment group
            earliest_date = min(creation_dates)
            group_creation_date = earliest_date.strftime(STANDARD_DATE_FORMAT)
            
            record = DeploymentGroupRecord(
                deployment_group_id=pk,
                deployment_group_name=deployment_group_name,
                creation_date=group_creation_date,
                deployments=group_deployments
            )
            
            serializer = DeploymentGroupSerializer(record)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            logger.exception(e)
            return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)