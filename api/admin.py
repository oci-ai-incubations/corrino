from django.contrib import admin
from api.models.models import Deployment, Manifest

admin.site.register(Deployment)
admin.site.register(Manifest)