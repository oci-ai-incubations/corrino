from django.contrib import admin
from api.models.deployment import Deployment
from api.models.manifest import Manifest
from api.models.gen_ai_model import GenAIModel, Precision, ModelFamily

admin.site.register(Deployment)
admin.site.register(Manifest)
admin.site.register(Precision)
admin.site.register(ModelFamily)
admin.site.register(GenAIModel)