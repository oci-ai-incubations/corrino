from django.urls import include, path
from rest_framework import routers

# from api.drf.corrino_api import DeploymentViewSet, ListDeploymentsViewSet, GetDeploymentViewSet, \
#     DeleteDeploymentViewSet, UndeployViewSet, DeploymentLogsViewSet
# from api.drf.custom import CustomViewSet
# from api.drf.deployment import DeploymentViewSet, DeployViewSet, SnipViewSet
from api.drf.deployment import DeploymentViewSet, DeployViewSet, UndeployViewSet, DeploymentLogsViewSet
from api.drf.snippet import SnippetDetail, SnippetList, SnippetViewSet
from api.views import UserViewSet, GroupViewSet
from api.drf.compartments import *
from api.drf.kubernetes import *
from api.drf.scaffold import *
from api.drf.regions import *
from api.drf.shapes import *


router = routers.DefaultRouter()
# router.register(r'deployment', DeploymentViewSet, basename='deployment')
# router.register(r'deploy', DeployViewSet, basename='deploy')
# router.register(r'snip', SnipViewSet, basename='snip')

# router.register(r'users', UserViewSet)
# router.register(r'groups', GroupViewSet)
# router.register(r'regions', RegionViewSet, basename='regions')
# router.register(r'region-subscriptions', RegionSubscriptionViewSet, basename='region-subscriptions')
# router.register(r'compartments', CompartmentViewSet, basename='compartments')
# router.register(r'tenancy', TenancyViewSet, basename='tenancy')
# router.register(r'shapes', ShapeViewSet, basename='shapes')
# router.register(r'addons', NotImplementedViewSet, basename='addons')
# router.register(r'recipes', NotImplementedViewSet, basename='recipes')
# router.register(r'activities', NotImplementedViewSet, basename='activities')

# router.register(r'snippet', SnippetViewSet, basename='snippet')
# router.register(r'snippets/', SnippetList.as_view(), basename='snippets')
# router.register(r'snippets/<int:pk>/', SnippetDetail.as_view(), basename='snippets')

# router.register(r'pods', K8sPodViewSet, basename='pods')
# router.register(r'custom', CustomViewSet, basename='custom')
# router.register(r'run', DriverViewSet, basename='run')

router.register(r'deployment', DeploymentViewSet, basename='deployment')
router.register(r'deploy', DeployViewSet, basename='deploy_deployment')
router.register(r'undeploy', UndeployViewSet, basename='undeploy_deployment')
router.register(r'deployment_logs', DeploymentLogsViewSet, basename='deployment_logs')


# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.

urlpatterns = [
    path('', include(router.urls)),
    # path('snippets/', SnippetList.as_view()),
    # path('snippets/<int:pk>/', SnippetDetail.as_view()),
]

urlpatterns += router.urls

