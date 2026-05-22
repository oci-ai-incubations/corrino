# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
import unittest
from unittest.case import skip

from django.test import TestCase

from .utils_ip_addr import IpAddrUtil
from .utils_log import DedupeFilter

logger = logging.getLogger("test")


@skip("skipping test case")
class UtilsTests(TestCase):
    """
    NOTE - these tests actually download the data to file.
    """

    pass


class IpAddrTest(TestCase):
    def test_ip_addr_ipv4_parsing(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")

        test_matrix = [
            ("10.0.0.0", "10.0.0.0"),
            ("https://10.0.0.0", "10.0.0.0"),
            ("http://10.0.0.0:1234", "10.0.0.0"),
            ("https://255.255.255.255:65535", "255.255.255.255"),
            ("https://256.1.2.3:80", None),  # invalid octet 256
            ("ftp://10.0.0.0", None),  # not ftp match
            ("10.0.0.0:999999", None),  # invalid port
        ]

        for original, expected in test_matrix:
            ip_addr = IpAddrUtil.extract_ipv4(original)
            self.assertEqual(ip_addr, expected)


class DedupeFilterTest(unittest.TestCase):
    def _rec(self, name="control", level=logging.ERROR, msg="hello %s", args=("world",)):
        return logging.LogRecord(
            name=name,
            level=level,
            pathname=__file__,
            lineno=1,
            msg=msg,
            args=args,
            exc_info=None,
        )

    def test_window_zero_passes_everything(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=0)
        for _ in range(5):
            self.assertTrue(f.filter(self._rec()))

    def test_window_suppresses_duplicates(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=60)
        self.assertTrue(f.filter(self._rec()))
        # second identical record within the window is suppressed
        self.assertFalse(f.filter(self._rec()))
        self.assertFalse(f.filter(self._rec()))

    def test_window_does_not_suppress_distinct(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=60)
        self.assertTrue(f.filter(self._rec(msg="same")))
        self.assertTrue(f.filter(self._rec(msg="different")))  # different message
        self.assertTrue(f.filter(self._rec(level=logging.WARNING, msg="same")))  # different level
        self.assertTrue(f.filter(self._rec(name="drf", msg="same")))  # different logger

    def test_window_keys_on_rendered_message(self):
        logger.info(f"{self.__class__.__name__} / {self._testMethodName}")
        f = DedupeFilter(window_seconds=60)
        # same format string but different args render to different messages
        self.assertTrue(f.filter(self._rec(msg="entry %s", args=("a",))))
        self.assertTrue(f.filter(self._rec(msg="entry %s", args=("b",))))
        self.assertFalse(f.filter(self._rec(msg="entry %s", args=("a",))))
