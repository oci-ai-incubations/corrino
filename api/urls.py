from django.urls import include, path
from rest_framework import routers

from api.drf.authentication import AuthenticationViewSet
from api.drf.compartments import CompartmentViewSet, TenancyViewSet
from api.drf.deployment import DeploymentViewSet, DeployViewSet, UndeployViewSet, DeploymentLogsViewSet, \
    CorrinoCmdViewSet, DeploymentDBModelViewSet, ValidateRecipeViewSet
from api.drf.kubernetes import K8sPodViewSet
from api.drf.manifest import K8sManifestViewSet
from api.drf.regions import RegionViewSet, RegionSubscriptionViewSet
from api.drf.shapes import ShapeViewSet
from api.drf.workspaces import WorkspaceViewSet

router = routers.DefaultRouter()

router.register(r'login', AuthenticationViewSet, basename='login')
router.register(r'workspace', WorkspaceViewSet, basename='workspace')
router.register(r'deployment', DeploymentViewSet, basename='deployment')
router.register(r'deployment_logs', DeploymentLogsViewSet, basename='deployment_logs')
router.register(r'deployment_model', DeploymentDBModelViewSet, basename='deployment_model')
router.register(r'validate', ValidateRecipeViewSet, basename='validate_recipe')
router.register(r'deploy', DeployViewSet, basename='deploy_deployment')
router.register(r'undeploy', UndeployViewSet, basename='undeploy_deployment')
router.register(r'cmd', CorrinoCmdViewSet, basename='cmd')

router.register(r'oci-regions', RegionViewSet, basename='oci-regions')
router.register(r'oci-region-subscriptions', RegionSubscriptionViewSet, basename='oci-region-subscriptions')
router.register(r'oci-compartments', CompartmentViewSet, basename='oci-compartments')
router.register(r'oci-tenancy', TenancyViewSet, basename='oci-tenancy')
router.register(r'oci-shapes', ShapeViewSet, basename='oci-shapes')

router.register(r'k8s-pods', K8sPodViewSet, basename='k8s-pods')
router.register(r'k8s-manifests', K8sManifestViewSet, basename='k8s-manifests')

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.

urlpatterns = [
    path('', include(router.urls)),
]

urlpatterns += router.urls
