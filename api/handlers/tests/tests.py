# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging

from django.test import TestCase

logger = logging.getLogger("test")


# @skip('skip / ControlPlaneHandlerTests')
class ControlPlaneHandlerTests(TestCase):
    # @skip('skip / test_nothing')
    def test_handler_todo(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
