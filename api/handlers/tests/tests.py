import logging

from django.test import TestCase


logger = logging.getLogger("test")

# @skip('skip / ControlPlaneHandlerTests')
class ControlPlaneHandlerTests(TestCase):

    # @skip('skip / test_nothing')
    def test_handler_todo(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

