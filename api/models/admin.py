from django.contrib import admin

from api.models.deployment import Deployment
from api.models.manifest import Manifest

admin.site.register(Deployment)
admin.site.register(Manifest)
