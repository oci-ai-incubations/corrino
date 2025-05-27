import logging
from unittest.case import skip
from django.test import TestCase

from .utils_ip_addr import IpAddrUtil

logger = logging.getLogger("test")


@skip('skipping test case')
class UtilsTests(TestCase):
    """
    NOTE - these tests actually download the data to file.
    """
    pass

class IpAddrTest(TestCase):
    
    def test_ip_addr_ipv4_parsing(self):
        logger.info(f'{self.__class__.__name__} / {self._testMethodName}')

        test_matrix = [
            ("10.0.0.0", "10.0.0.0"),
            ("https://10.0.0.0", "10.0.0.0"),
            ("http://10.0.0.0:1234", "10.0.0.0"),
            ("https://255.255.255.255:65535", "255.255.255.255"),
            ("https://256.1.2.3:80", None), # invalid octet 256
            ("ftp://10.0.0.0", None), # not ftp match
            ("10.0.0.0:999999", None) # invalid port
        ]

        for original, expected in test_matrix:
            ip_addr = IpAddrUtil.extract_ipv4(original)
            self.assertEqual(ip_addr, expected)
