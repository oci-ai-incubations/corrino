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

logger = logging.getLogger("drf")



# ----------------------------------------------------------------------------------------

# ----------------------------------------------------------------------------------------


from rest_framework import viewsets


class ManifestModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manifest
        fields = ['id', 'uuid', 'yaml', 'created_at']


class WorkspaceManifestViewSet(viewsets.ReadOnlyModelViewSet):
    """
    This viewset automatically provides `list` and `retrieve` actions.
    """
    queryset = Manifest.objects.all()
    serializer_class = ManifestModelSerializer

#