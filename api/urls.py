from django.urls import include, path
from rest_framework import routers
from api.views import JournalViewSet, UserViewSet, GroupViewSet
from .rest_custom import CustomViewSet
# from .rest_driver import DriverViewSet

router = routers.DefaultRouter()
router.register(r'users', UserViewSet)
router.register(r'groups', GroupViewSet)
router.register(r'journals', JournalViewSet)
router.register(r'custom', CustomViewSet, basename='custom')
# router.register(r'run', DriverViewSet, basename='run')

# Wire up our API using automatic URL routing.
# Additionally, we include login URLs for the browsable API.

urlpatterns = [
    path('', include(router.urls)),
]

urlpatterns += router.urls

