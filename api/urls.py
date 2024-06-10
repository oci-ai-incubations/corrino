from django.urls import include, path
from rest_framework import routers
from api.views import JournalViewSet, UserViewSet, GroupViewSet
from .api_compartments import *
from .api_custom import CustomViewSet
# from .rest_driver import DriverViewSet
from .api_deployments import DeploymentViewSet
from .api_k8s import K8sPodViewSet
from .api_not_implemented import *
from .api_regions import *
from .api_shapes import *


router = routers.DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'groups', GroupViewSet)
router.register(r'regions', RegionViewSet, basename='regions')
router.register(r'region-subscriptions', RegionSubscriptionViewSet, basename='region-subscriptions')
router.register(r'compartments', CompartmentViewSet, basename='compartments')
router.register(r'tenancy', TenancyViewSet, basename='tenancy')
router.register(r'shapes', ShapeViewSet, basename='shapes')
router.register(r'addons', NotImplementedViewSet, basename='addons')
router.register(r'deployments', NotImplementedViewSet, basename='deployments')
router.register(r'recipes', NotImplementedViewSet, basename='recipes')
router.register(r'activities', NotImplementedViewSet, basename='activities')
router.register(r'journals', JournalViewSet)

router.register(r'pods', K8sPodViewSet, basename='pods')

# router.register(r'custom', CustomViewSet, basename='custom')
# router.register(r'run', DriverViewSet, basename='run')

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.

urlpatterns = [
    path('', include(router.urls)),
]

urlpatterns += router.urls

