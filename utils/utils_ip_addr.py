import re
from typing import Optional

class IpAddrUtil(object):

    # Strict enforcement of actual octect 255.255.255.255
    _octet = r"(?:25[0-5]|2[0-4]\d|[01]?\d?\d)"

    # Compile a regex that:
    # - Optionally matches http:// or https://
    # - Captures four valid octects separated by dots
    # - Optionally matches port :port (1-5 digits)
    _ip_regex = re.compile(
        rf"""
        ^(?:https?://)?              # optional http:// or https://
        (?P<ip>
        (?:{_octet}\.){{3}}{_octet}  # four 0-255 octets
        )
        (?::\d{{1,5}})?              # optional :port (1-5 digits)
        $""",
        re.VERBOSE,
    )

    @classmethod
    def extract_ipv4(cls, ip: str) -> Optional[str]:
        """ Return the IPv4 address from s (with each octet 0-255),
            or None if no valid pattern is found.
        """
        m = cls._ip_regex.match(ip)
        return m.group("ip") if m else None
