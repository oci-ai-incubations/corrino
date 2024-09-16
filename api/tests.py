
import logging
from django.test import TestCase

from api.control_plane.digest import Digest
from api.models import Deployment

logger = logging.getLogger("test")

class DeploymentModelTest(TestCase):
    """
    See https://docs.djangoproject.com/en/4.1/topics/db/queries/#querying-jsonfield
    """

    def test_deployment_filter_queries(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        cmd = Digest()
        cmd.add_data('a', True)
        cmd.add_data('b', {'whatever': 30, "what": False})
        cmd.add_data('c', 'ok')
        cmd.add_data('user_id', 5000)
        cmd.add_data('owner', 'Bob')
        Deployment.create_entry(cmd, '8w0e9r8w9er8we')

        cmd.add_data('a', False)
        cmd.add_data('b', {'whatever': 30000, "goober": True})
        cmd.add_data('c', 'not ok')
        cmd.add_data('d', 1)
        cmd.add_data('user_id', 5001)
        cmd.add_data('owner', 'Bob')
        Deployment.create_entry(cmd, 'owerioweiroweir')

        # (2 matches)
        results = Deployment.objects.all()
        self.assertTrue(len(results) == 2)
        for worker in results:
            cmd = worker.get_cmd()
            self.assertIsInstance(cmd, Digest)

        # Boolean value
        results = Deployment.objects.filter(command__data__a=True)
        self.assertTrue(len(results) == 1)

        # nested
        results = Deployment.objects.filter(command__data__b__whatever=30)
        self.assertTrue(len(results) == 1)

        # String value
        results = Deployment.objects.filter(command__data__c='ok')
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute is present and has value
        results = Deployment.objects.filter(command__data__d=1)
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute is present
        results = Deployment.objects.filter(command__data__d__isnull=False)
        self.assertTrue(len(results) == 1)

        # find entry where 'd' attribute not present
        results = Deployment.objects.filter(command__data__d__isnull=True)
        self.assertTrue(len(results) == 1)

        # specific integer
        results = Deployment.objects.filter(command__data__user_id=5000)
        self.assertTrue(len(results) == 1)

        # match multiple (2 matches)
        results = Deployment.objects.filter(command__data__owner='Bob')
        self.assertTrue(len(results) == 2)

        # specific dict
        results = Deployment.objects.filter(command__data__b={'whatever': 30000, "goober": True})
        self.assertTrue(len(results) == 1)

        # variables
        whatever_value = 30000
        goober_value = True
        results = Deployment.objects.filter(command__data__b={'whatever': whatever_value, "goober": goober_value})
        self.assertTrue(len(results) == 1)

        # top dict contains (2 matches)
        results = Deployment.objects.filter(command__data__contains={'owner': 'Bob'})
        self.assertTrue(len(results) == 2)

        # nested dict contains
        results = Deployment.objects.filter(command__data__b__contains={'goober': True})
        self.assertTrue(len(results) == 1)

        # nested dict contains multiple key/value pairs
        results = Deployment.objects.filter(command__data__b__contains={'goober': True, 'whatever': 30000})
        self.assertTrue(len(results) == 1)

        # ignore case anywhere
        results = Deployment.objects.filter(command__data__icontains='GOOBER')
        self.assertTrue(len(results) == 1)

        # has keys (2 matches)
        results = Deployment.objects.filter(command__data__has_keys=['owner','user_id'])
        self.assertTrue(len(results) == 2)

        # has any keys
        results = Deployment.objects.filter(command__data__has_any_keys=['nope','d'])
        self.assertTrue(len(results) == 1)

