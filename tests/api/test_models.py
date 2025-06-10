import logging
from django.test import TestCase
from django.conf import settings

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

        # PostgreSQL-specific JSON field operations
        # These are only supported when using PostgreSQL as the backend
        if getattr(settings, 'SUPPORTS_JSON_FIELD_OPERATIONS', False):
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

    def test_get_entry_by_uuid(self):
        """
        Test retrieving deployments by UUID
        """
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')
        
        # Create test deployments with specific UUIDs
        test_uuid1 = 'test-uuid-12345'
        test_uuid2 = 'test-uuid-67890'
        non_existent_uuid = 'non-existent-uuid'
        
        # Create first deployment
        cmd1 = Digest()
        cmd1.add_data('name', 'Test Deployment 1')
        cmd1.add_data('version', 1)
        Deployment.create_entry(cmd1, test_uuid1)
        
        # Create second deployment
        cmd2 = Digest()
        cmd2.add_data('name', 'Test Deployment 2')
        cmd2.add_data('version', 2)
        Deployment.create_entry(cmd2, test_uuid2)
        
        # Test retrieving by valid UUID
        deployment1 = Deployment.get_entry_by_uuid(test_uuid1)
        self.assertIsNotNone(deployment1)
        self.assertEqual(deployment1.uuid, test_uuid1)
        
        # Verify the data in the retrieved deployment
        cmd_data = deployment1.get_cmd()
        self.assertEqual(cmd_data.get_data('name'), 'Test Deployment 1')
        self.assertEqual(cmd_data.get_data('version'), 1)
        
        # Test retrieving by second valid UUID
        deployment2 = Deployment.get_entry_by_uuid(test_uuid2)
        self.assertIsNotNone(deployment2)
        self.assertEqual(deployment2.uuid, test_uuid2)
        
        # Test retrieving by non-existent UUID should return None
        deployment_none = Deployment.get_entry_by_uuid(non_existent_uuid)
        self.assertIsNone(deployment_none)


class CanonicalNameTest(TestCase):
    """
    """
    def test_name_with_dashes(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        #  this matrix is a list of tuples where
        #       first element is the user-provided deployment name
        #       second element is the canonical deployment name

        test_deployment_name_matrix = [
            ('with_underscores','with-underscores'),
            ('with spaces','with-spaces'),
            ('this-is-as-is','this-is-as-is'),
            ('GPU-TEST-123 A', 'gpu-test-123-a'),
            ("Vishnu's GPU-TeSt", 'vishnu-s-gpu-test'),
            ("1234567890 1234567890-1234567890&1234567890", '1234567890-1234567890-1234567890'), # test truncation
        ]

        for original, expected in test_deployment_name_matrix:
            canonical = Digest.get_canonical_form(original)
            # logger.info(f'{original} / {canonical} / {expected}')
            self.assertEqual(canonical, expected)
