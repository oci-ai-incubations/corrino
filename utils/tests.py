import logging
from unittest.case import skip
from django.test import TestCase

logger = logging.getLogger("test")


@skip('skipping test case')
class UtilsTests(TestCase):
    """
    NOTE - these tests actually download the data to file.
    """
    pass