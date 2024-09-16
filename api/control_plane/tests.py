import logging
from unittest import skip
from django.test import TestCase

from api.control_plane.digest import Digest

logger = logging.getLogger("test")


# @skip('skip / DigestTests')
class DigestTests(TestCase):
    """
    """

    def test_canonical_name(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        digest = Digest()

        digest.set_canonical_name('HELLO this is a test')
        self.assertEqual('hello-this-is-a-test', digest.get_canonical_name())

        digest.set_canonical_name('--doing something     ')
        self.assertEqual('doing-something', digest.get_canonical_name())

        #  test max length
        digest.set_canonical_name('123456789012345678901234567890')
        self.assertEqual(Digest.canonical_name_max_length, len(digest.get_canonical_name()))

        digest.set_canonical_name('!@#$%^&*() doing something  -[]{}')
        self.assertEqual('doing-something', digest.get_canonical_name())

        digest.set_canonical_name('Recipe A-1.3')
        self.assertEqual('recipe-a13', digest.get_canonical_name())

