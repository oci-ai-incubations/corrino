import logging

from rest_framework.viewsets import ViewSet

from api.control_plane.cluster import ClusterInterface
from utils import JsonUtil

from rest_framework import serializers

from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from api.sdk.k8s_dao import KubernetesDao
from utils import performance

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


class WorkspaceSerializer(serializers.Serializer):
    digest = serializers.JSONField()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


class WorkspacePodsLabelsSerializer(serializers.Serializer):
    app = serializers.CharField()
    io_component = serializers.CharField(source="app.kubernetes.io/component")
    io_instance = serializers.CharField(source="app.kubernetes.io/instance")
    io_managed_by = serializers.CharField(source="app.kubernetes.io/managed-by")
    io_name = serializers.CharField(source="app.kubernetes.io/name")
    io_version = serializers.CharField(source="app.kubernetes.io/version")
    sh_chart = serializers.CharField(source="helm.sh/chart")
    pod_template_hash = serializers.CharField(source="pod-template-hash")

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


class WorkspacePodsSerializer(serializers.Serializer):
    name = serializers.CharField()
    namespace = serializers.CharField()
    labels = WorkspacePodsLabelsSerializer()

    def create(self, validated_data):
        pass

    def update(self, instance, validated_data):
        pass


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

WORKSPACE_RETRIEVAL_EXAMPLE = OpenApiExample(
    "Successful oci workspace details retrieval",
    summary="Workspace details successful retrieval example",
    value=[
        {
            "env": {
                "tenancy_id": "...",
                "compartment_id": "...",
                "oke_cluster_id": "...",
                "control_plane_version": "",
                "kubernetes_version": "v1.31.1",
                "terraform_timestamp": "",
                "endpoint_base": "...",
                "region": "eu-frankfurt-1",
            },
            "system": {
                "corrino-cp": {"type": "Ingress", "name": "corrino-cp-ingress", "public_endpoint": "..."},
                "ingress-nginx-controller": {
                    "type": "LoadBalancer",
                    "name": "ingress-nginx-controller",
                    "public_ip": "...",
                },
            },
            "add_ons": {
                "grafana": {
                    "type": "Ingress",
                    "name": "grafana-ingress",
                    "public_endpoint": "...",
                    "username": "admin",
                    "token": "not-configured",
                },
                "mlflow": {"type": "Ingress", "name": "mlflow-ingress", "public_endpoint": "..."},
                "prometheus": {"type": "Ingress", "name": "prometheus-ingress", "public_endpoint": "..."},
            },
            "recipes": {
                "api-server-1-llama-stac-25e1be3b": {
                    "type": "Ingress",
                    "name": "recipe-api-server-1-llama-stac-25e1be3b-ingress",
                    "public_endpoint": "...",
                    "canonical-name": "api-server-1-llama-stac-25e1be3b",
                    "deployment-uuid": "0b6423cc40e00673a8c2ed9dddf75297",
                }
            },
            "deployment_groups": {
                "my-inference-stack": {
                    "deployment_group_id": "a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4",
                    "deployments": {
                        "embedding-model-my-infer-a1b2c3d4": {
                            "uuid": "1234567890abcdef1234567890abcdef",
                            "state": "monitoring",
                        },
                        "llm-server-my-inference-a1b2c3d4": {
                            "uuid": "abcdef1234567890abcdef1234567890",
                            "state": "deploying",
                        },
                    },
                }
            },
        }
    ],
    response_only=True,
)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

WORKSPACE_PODS_EXAMPLE = OpenApiExample(
    "Successful oci pods' details retrieval",
    summary="Workspace pods' details successful retrieval example",
    value=[
        [
            {
                "name": "cert-manager-5f58985b79-t4lcq",
                "namespace": "cluster-tools",
                "labels": {
                    "app": "cert-manager",
                    "app.kubernetes.io/component": "controller",
                    "app.kubernetes.io/instance": "cert-manager",
                    "app.kubernetes.io/managed-by": "Helm",
                    "app.kubernetes.io/name": "cert-manager",
                    "app.kubernetes.io/version": "v1.10.1",
                    "helm.sh/chart": "cert-manager-v1.10.1",
                    "pod-template-hash": "5f58985b79",
                },
            },
            {
                "name": "cert-manager-cainjector-5cdbcddbc8-vmxpb",
                "namespace": "cluster-tools",
                "labels": {
                    "app": "cainjector",
                    "app.kubernetes.io/component": "cainjector",
                    "app.kubernetes.io/instance": "cert-manager",
                    "app.kubernetes.io/managed-by": "Helm",
                    "app.kubernetes.io/name": "cainjector",
                    "app.kubernetes.io/version": "v1.10.1",
                    "helm.sh/chart": "cert-manager-v1.10.1",
                    "pod-template-hash": "5cdbcddbc8",
                },
            },
        ]
    ],
    response_only=True,
)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


class WorkspaceViewSet(ViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = WorkspaceSerializer

    @extend_schema(
        operation_id="workspace_list",
        summary="Workspace details",
        description="""**Retrieve the a list of your workspace details**""",
        responses={
            200: OpenApiResponse(
                response=serializer_class,
                description="Workspace details retrieved successfully",
                examples=[WORKSPACE_RETRIEVAL_EXAMPLE],
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["workspace"],
    )
    @performance(label="WorkspaceViewSet", log_info=True, emit_metric=True)
    def list(self, request):
        workspace = ClusterInterface.get_workspace()
        schema = JsonUtil.get_json_schema_file_contents("workspace.schema.json")
        JsonUtil.validate_json_schema(instance=workspace, schema=schema)
        return Response(data=workspace)


class WorkspacePodViewSet(viewsets.ViewSet):
    """
    API for workspace pods.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = WorkspacePodsSerializer

    @extend_schema(
        operation_id="workspace_pods_retrieve",
        summary="Workspace pods' details",
        description="""**Retrieve the details of the pods in your workspace**""",
        responses={
            200: OpenApiResponse(
                response=WorkspacePodsSerializer,
                description="Workspace pods' details retrieved successfully",
                examples=[WORKSPACE_PODS_EXAMPLE],
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["workspace_pods"],
    )
    @performance(label="WorkspacePodViewSet", log_info=True, emit_metric=True)
    def list(self, request):
        items = KubernetesDao.get_pod_list_all()

        response = []
        for item in items:
            metadata = item.metadata
            response.append({"name": metadata.name, "namespace": metadata.namespace, "labels": metadata.labels})

        return Response(data=response)
