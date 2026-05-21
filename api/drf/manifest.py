import logging

from django import db
from rest_framework import serializers
from rest_framework import status
from rest_framework.response import Response
from rest_framework.viewsets import ViewSet
from rest_framework.permissions import IsAuthenticated
from api.control_plane.manager import ControlPlaneManager
from api.models.deployment import Deployment
from api.models.manifest import Manifest
from django.shortcuts import get_object_or_404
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


# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------

WORKSPACE_MANIFEST_EXAMPLE = OpenApiExample(
    "Successful oci manifests' details retrieval",
    summary="Workspace manifest details successful retrieval example",
    value=[
        [
            {
                "id": 59,
                "uuid": "112dd7fa68bd889544badbded97155fe",
                "yaml": 'apiVersion: networking.k8s.io/v1\nkind: Ingress\nmetadata:\n  name:  recipe-llamastack-app-group8-52598894-ingress\n  annotations:\n    cert-manager.io/cluster-issuer: "letsencrypt-prod"\n    kubernetes.io/ingress.class: nginx\n    #nginx.ingress.kubernetes.io/rewrite-target: /\n  labels:\n    corrino/deployment-uuid: "112dd7fa68bd889544badbded97155fe"\n    corrino/canonical-name: "llamastack-app-group8-52598894"\nspec:\n  tls:\n    - hosts:\n        -  llamastack-app-group8\n      secretName: recipe-llamastack-app-group8-52598894-tls\n  rules:\n    - host: \n      http:\n        paths:\n          - pathType: Prefix\n            path: "/"\n            backend:\n              service:\n                name: recipe-llamastack-app-group8-52598894\n                port:\n                  number: 80',
                "created_at": "2025-08-07T11:34:20.356018Z",
            },
            {
                "id": 58,
                "uuid": "112dd7fa68bd889544badbded97155fe",
                "yaml": 'apiVersion: v1\nkind: Service\nmetadata:\n  name: recipe-llamastack-app-group8-52598894\n  labels:\n    corrino/deployment-uuid: "112dd7fa68bd889544badbded97155fe"\nspec:\n  ports:\n  - name: default\n    port: 80\n    targetPort: 8321\n  selector:\n    app: recipe-llamastack-app-group8-52598894',
                "created_at": "2025-08-07T11:34:19.838979Z",
            },
        ]
    ],
    response_only=True,
)

WORKSPACE_MANIFEST_ID_EXAMPLE = OpenApiExample(
    "Successful oci manifest details retrieval",
    summary="Workspace for specific manifest details successful retrieval example",
    value=[
        {
            "id": 31,
            "uuid": "e3d7eeb8f4a486640d084590fa58f089",
            "yaml": 'apiVersion: networking.k8s.io/v1\nkind: Ingress\nmetadata:\n  name:  recipe-api-server-llama-stack-25e1be3b-ingress\n  annotations:\n    cert-manager.io/cluster-issuer: "letsencrypt-prod"\n    kubernetes.io/ingress.class: nginx\n    #nginx.ingress.kubernetes.io/rewrite-target: /\n  labels:\n    corrino/deployment-uuid: "e3d7eeb8f4a486640d084590fa58f089"\n    corrino/canonical-name: "api-server-llama-stack-25e1be3b"\nspec:\n  tls:\n    - hosts:\n        -  api-server-llama-st\n      secretName: recipe-api-server-llama-stack-25e1be3b-tls\n  rules:\n    - host: api-server-llama-st\n      http:\n        paths:\n          - pathType: Prefix\n            path: "/"\n            backend:\n              service:\n                name: recipe-api-server-llama-stack-25e1be3b\n                port:\n                  number: 80',
            "created_at": "2025-08-07T09:05:36.974267Z",
        }
    ],
    response_only=True,
)

# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


from rest_framework import viewsets


class ManifestModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manifest
        fields = ["id", "uuid", "yaml", "created_at"]


class WorkspaceManifestViewSet(viewsets.ReadOnlyModelViewSet):
    """
    API for getting the workspace manifest details.
    """

    serializer_class = ManifestModelSerializer

    @extend_schema(
        operation_id="workspace_manifests_retrieve",
        summary="Workspace manifests details",
        description="""**Retrieve the list of the manifests in the workspace and their details**""",
        responses={
            200: OpenApiResponse(
                response=ManifestModelSerializer,
                description="Workspace manifests' details retrieved successfully",
                examples=[WORKSPACE_MANIFEST_EXAMPLE],
            ),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["workspace_manifests"],
    )
    @performance(label="WorkspaceManifestViewSet", log_info=True, emit_metric=True)
    def list(self, request, *args, **kwargs):
        queryset = Manifest.objects.all()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @extend_schema(
        operation_id="workspace_manifests_id_retrieve",
        summary="Workspace manifest details",
        description="""**Retrieve the manifest details for the manifest id**""",
        parameters=[
            OpenApiParameter(
                name="id", type=OpenApiTypes.STR, location=OpenApiParameter.PATH, description="Manifest ID"
            )
        ],
        responses={
            200: OpenApiResponse(
                response=ManifestModelSerializer,
                description="Workspace manifest details retrieved successfully",
                examples=[WORKSPACE_MANIFEST_ID_EXAMPLE],
            ),
            404: OpenApiResponse(description="Manifest id not found"),
            500: OpenApiResponse(description="Internal server error"),
        },
        tags=["workspace_manifests"],
    )
    @performance(label="WorkspaceManifestViewSet", log_info=True, emit_metric=True)
    def retrieve(self, request, *args, **kwargs):
        obj = get_object_or_404(Manifest, pk=kwargs["pk"])
        serializer = self.get_serializer(obj)
        return Response(serializer.data)
