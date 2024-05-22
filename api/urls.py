from django.urls import include, path
from rest_framework import routers
from api.views import JournalViewSet, UserViewSet, GroupViewSet
from .api_activities import ActivityViewSet
from .api_addons import AddOnViewSet
from .api_compartments import CompartmentViewSet, TenancyViewSet
from .api_custom import CustomViewSet
# from .rest_driver import DriverViewSet
from .api_deployments import DeploymentViewSet
from .api_not_implemented import NotImplementedViewSet
from .api_recipes import RecipeViewSet
from .api_regions import RegionViewSet

router = routers.DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'groups', GroupViewSet)
router.register(r'regions', RegionViewSet, basename='regions')
router.register(r'compartments', CompartmentViewSet, basename='compartments')
router.register(r'tenancy', TenancyViewSet, basename='tenancy')
router.register(r'addons', NotImplementedViewSet, basename='addons')
router.register(r'deployments', NotImplementedViewSet, basename='deployments')
router.register(r'recipes', NotImplementedViewSet, basename='recipes')
router.register(r'activities', NotImplementedViewSet, basename='activities')
router.register(r'journals', JournalViewSet)

# router.register(r'custom', CustomViewSet, basename='custom')
# router.register(r'run', DriverViewSet, basename='run')

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.

urlpatterns = [
    path('', include(router.urls)),
]

urlpatterns += router.urls

