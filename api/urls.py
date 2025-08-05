from django.urls import include, path
from rest_framework import routers

from api.drf.authentication import AuthenticationViewSet
from api.drf.compartments import CompartmentViewSet, TenancyViewSet
from api.drf.deployment import DeploymentViewSet, DeployViewSet, UndeployViewSet, DeploymentLogsViewSet, \
    ValidateRecipeViewSet, DeploymentDigestViewSet, ArchiveViewSet, DeploymentGroupsViewSet
from api.drf.manifest import WorkspaceManifestViewSet
from api.drf.regions import RegionViewSet, RegionSubscriptionViewSet
from api.drf.shapes import ShapeViewSet, GpuShapeAvailabilityViewSet, GpuQuotaCapacityViewSet
from api.drf.workspaces import WorkspaceViewSet, WorkspacePodViewSet
from api.drf.limits import ComputeLimitViewSet
from api.drf.metrics import MetricsViewSet
from api.drf.pod_logs import PodLogsViewSet, PodsByNamespaceViewSet, PodEventsViewSet, DescribePodViewSet
from api.drf.secrets import SecretsViewSet
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from api.drf.compute_model_size import ComputeModelSizeViewSet
from api.models.gen_ai_model import GenAIModelDatabaseViewSet

router = routers.DefaultRouter()

router.register(r'login', AuthenticationViewSet, basename='login')
router.register(r'validate', ValidateRecipeViewSet, basename='validate_recipe')
router.register(r'deployment', DeploymentViewSet, basename='deployment')
router.register(r'deployment_logs', DeploymentLogsViewSet, basename='deployment_logs')
router.register(r'deployment_digests', DeploymentDigestViewSet, basename='deployment_digests')
router.register(r'deployment_groups', DeploymentGroupsViewSet, basename='deployment_groups')
# router.register(r'deployment_model', DeploymentDBModelViewSet, basename='deployment_model')
router.register(r'deploy', DeployViewSet, basename='deploy_deployment')
router.register(r'undeploy', UndeployViewSet, basename='undeploy_deployment')
router.register(r'archive', ArchiveViewSet, basename='archive_deployment')

router.register(r'workspace', WorkspaceViewSet, basename='workspace')
router.register(r'workspace_pods', WorkspacePodViewSet, basename='workspace_pods')
router.register(r'workspace_manifests', WorkspaceManifestViewSet, basename='workspace_manifests')

router.register(r'oci_regions', RegionViewSet, basename='oci_regions')
router.register(r'oci_region_subscriptions', RegionSubscriptionViewSet, basename='oci_region_subscriptions')
router.register(r'oci_compartments', CompartmentViewSet, basename='oci_compartments')
router.register(r'oci_tenancy', TenancyViewSet, basename='oci_tenancy')
router.register(r'oci_shapes', ShapeViewSet, basename='oci_shapes')
router.register(r'oci_gpu_capacity', GpuShapeAvailabilityViewSet, basename='oci_gpu_capacity')
router.register(r'oci_gpu_quota_capacity', GpuQuotaCapacityViewSet, basename='oci_gpu_quota_capacity')

router.register(r'oci_compute_limits', ComputeLimitViewSet, basename='oci_compute_limits')

router.register(r'secrets', SecretsViewSet, basename='secrets')

router.register(r'compute_model_size', ComputeModelSizeViewSet, basename='compute_model_size')
router.register(r'genai_models_database', GenAIModelDatabaseViewSet, basename='genai_models_database')
# Remove the router registration for pod_logs
# router.register(r'pod_logs', PodLogsViewSet, basename='pod_logs')
router.register(r'pods_by_namespace', PodsByNamespaceViewSet, basename='pods_by_namespace')

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.

urlpatterns = [
    path('', include(router.urls)),
    path("metrics/", MetricsViewSet.as_view()),
    # Schema URL that provides detailed API definitions for Swagger UI rendering
    path("schema/", SpectacularAPIView.as_view(), name='schema'),
    # URL for accessing Swagger UI interface of the APIs
    path("swagger-ui/", SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),   
    # Add custom URL pattern for pod_logs
    path("pod_logs/<str:namespace>/<str:pod_name>/", PodLogsViewSet.as_view({"get": "retrieve"})),
    # Add new URL pattern for pod_logs by deployment UUID
    path("pod_logs/<str:deployment_uuid>/", PodLogsViewSet.as_view({"get": "list_deployment_pods"})),
    # Add new URL pattern for pod_events
    path("pod_events/<str:namespace>/<str:pod_name>/", PodEventsViewSet.as_view({"get": "retrieve"})),
    # Add new URL pattern for describe_pod
    path("describe_pod/<str:namespace>/<str:pod_name>/", DescribePodViewSet.as_view({"get": "retrieve"})),
    
]

urlpatterns += router.urls
