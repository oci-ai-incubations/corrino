import logging
from django.test import TestCase

from api.control_plane.digest import Digest

logger = logging.getLogger("test")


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
