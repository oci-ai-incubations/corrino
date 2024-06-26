from django.urls import include, path
from rest_framework import routers

from api.drf.compartments import CompartmentViewSet, TenancyViewSet
from api.drf.deployment import DeploymentViewSet, DeployViewSet, UndeployViewSet, DeploymentLogsViewSet
from api.drf.kubernetes import K8sPodViewSet
from api.drf.regions import RegionViewSet, RegionSubscriptionViewSet
from api.drf.shapes import ShapeViewSet

router = routers.DefaultRouter()

# router.register(r'django_users', UserViewSet)
# router.register(r'django_groups', GroupViewSet)

router.register(r'deployment', DeploymentViewSet, basename='deployment')
router.register(r'deploy', DeployViewSet, basename='deploy_deployment')
router.register(r'undeploy', UndeployViewSet, basename='undeploy_deployment')
router.register(r'deployment_logs', DeploymentLogsViewSet, basename='deployment_logs')

router.register(r'regions', RegionViewSet, basename='regions')
router.register(r'region-subscriptions', RegionSubscriptionViewSet, basename='region-subscriptions')
router.register(r'compartments', CompartmentViewSet, basename='compartments')
router.register(r'tenancy', TenancyViewSet, basename='tenancy')
router.register(r'shapes', ShapeViewSet, basename='shapes')

router.register(r'pods', K8sPodViewSet, basename='pods')

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.

urlpatterns = [
    path('', include(router.urls)),
]

urlpatterns += router.urls

