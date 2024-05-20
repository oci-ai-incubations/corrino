from django.http import JsonResponse
from django.views import View
from background.background_redis import RedisBackgroundTaskManager


class RedisServiceView(View):

    def get(self, *args, **kwargs):
        RedisBackgroundTaskManager.dispatch_all_active_entries()

        return JsonResponse({
            "success": True},
            status=200)
