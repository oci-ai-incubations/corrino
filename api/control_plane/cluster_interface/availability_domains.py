# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
"""Availability-domain nomination for node-pool provisioning.

When Corrino provisions a shared node pool or instance pool, it picks
which OCI availability domain (AD) to try first, then falls back to
others if the first attempt hits a capacity error. The state of which
ADs have been tried — and which one finally succeeded — lives on the
``Digest`` under the ``availability_domains`` key.

This module owns that lifecycle:

  - :meth:`AvailabilityDomainCoordinator.nominate_availability_domain` —
    mark the next untried AD as ``nominated`` and return its name.
  - :meth:`get_nominated_availability_domain` — return the AD that was
    nominated most recently.
  - :meth:`mark_nominated_availability_domain_as_successful` — record
    that the last-nominated AD's provisioning succeeded.
  - :meth:`has_untried_availability_domains_nominations` — true while
    there is at least one AD we haven't tried yet.
  - :meth:`get_availability_domain_resource` — accessor / initializer
    for the on-Digest list.

The list of ADs themselves is fetched once from
:class:`api.control_plane.compute.ComputeInterface` and cached on the
class.
"""

from api.control_plane.compute import ComputeInterface
from api.control_plane.digest import Digest
from api.exceptions import ProvisioningNoCapacityInAnyAvailDomainError


class AvailabilityDomainCoordinator:
    """Tracks AD nomination state across retried node-pool provision attempts."""

    # Cached list of OCI AvailabilityDomain objects (populated lazily on first call).
    # Tests reset this between cases by setting it back to ``None``.
    availability_domains = None

    @classmethod
    def nominate_availability_domain(cls, cmd: Digest):
        """Nominate the next untried AD; record it on the Digest; return its name.

        Raises ``ProvisioningNoCapacityInAnyAvailDomainError`` if every AD has
        already been tried.
        """
        resource = cls.get_availability_domain_resource(cmd=cmd)
        for record in resource:
            if record.get("nominated") is None:
                record["nominated"] = True
                return record.get("name")

        raise ProvisioningNoCapacityInAnyAvailDomainError(
            "Capacity Issue / no capacity for the requested shape in any availability domain"
        )

    @classmethod
    def get_nominated_availability_domain(cls, cmd: Digest):
        """Return the AD nominated most recently (the last one with ``nominated=True``)."""
        resource = cls.get_availability_domain_resource(cmd=cmd)
        nominated = None
        for record in resource:
            if record.get("nominated"):
                nominated = record.get("name")
        return nominated

    @classmethod
    def mark_nominated_availability_domain_as_successful(cls, cmd: Digest):
        """Record that the last-nominated AD's provisioning succeeded.

        Only call this once node-pool provisioning has completed without error.
        """
        nominee = cls.get_nominated_availability_domain(cmd=cmd)
        resource = cls.get_availability_domain_resource(cmd=cmd)
        for record in resource:
            if record.get("name") is nominee:
                record["successful"] = True

    @classmethod
    def has_untried_availability_domains_nominations(cls, cmd: Digest):
        """True iff at least one AD has not been nominated yet."""
        cmd_ad_list = cls.get_availability_domain_resource(cmd=cmd)
        return any(record.get("nominated") is None for record in cmd_ad_list)

    @classmethod
    def get_availability_domain_resource(cls, cmd: Digest) -> list:
        """Get or initialize the on-Digest AD record list.

        First call populates :attr:`availability_domains` from
        :class:`ComputeInterface` and seeds an empty record per AD onto the
        Digest. Subsequent calls return the same list so callers can mutate
        the records in place.
        """
        if cls.availability_domains is None:
            cls.availability_domains = ComputeInterface.get_availability_domains()

        resource = cmd.get_data(key="availability_domains")

        if resource is None:
            resource = list()
            cmd.add_data(key="availability_domains", value=resource)

        if len(resource) == 0:
            for availability_domain in cls.availability_domains:
                record = {"name": availability_domain.name}
                resource.append(record)

        return resource
