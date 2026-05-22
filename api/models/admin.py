# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
from django.contrib import admin

from api.models.deployment import Deployment
from api.models.manifest import Manifest

admin.site.register(Deployment)
admin.site.register(Manifest)
