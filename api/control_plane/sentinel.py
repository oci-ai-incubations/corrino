# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
import logging
import time

import oci
import urllib3

from api.exceptions import (
    ControlPlaneEphemeralError,
    ControlPlaneError,
    OCIConnectionTimeoutEphemeralError,
    OCINotFoundError,
    ProvisioningNodeShapeConfigError,
    ProvisioningNoHostCapacityError,
    ProvisioningNoHostCapacityInRegionError,
)

logger = logging.getLogger("control")

error_marker_no_capacity_in_region = "Invalid nodeShape: Node shape and image are not compatible"
error_marker_no_capacity_in_ad = "Node shape is unavailable in subnet availability domain"
error_invalid_shape_config = "Invalid ShapeConfig"
error_code_conflict = "Conflict"
error_code_not_auth_or_not_found = "NotAuthorizedOrNotFound"


def control_plane_sentinel(label: str):
    """
    Decorator serves two purposes:
    1) intercept exceptions for flow of control purposes.
    2) capture and log function performance metric.
    """

    def decorator(func):
        def wrapper(*args, **kwargs):
            start = time.perf_counter()

            response = None
            exception_response = None

            try:
                response = func(*args, **kwargs)

            except Exception as exception:
                exception_response = manage_flow_of_control(label, exception)

            end = time.perf_counter()
            elapsed = end - start

            logger.debug(f"Performance / {label} -> {elapsed:.3f} seconds")

            if exception_response is not None:
                raise exception_response

            return response

        return wrapper

    return decorator


def manage_flow_of_control(label, exception):
    """
    for cases where we need to re-characterize an exception for flow-of-control purposes
    or clean up an exception's presentation before it gets added to the command log.

    if this method returns an Exception, it will be re-thrown.  If nothing is returned,
    the caller will ignore the exception (an extreme edge case).
    """

    logger.warning(f"Sentinel / manage_flow_of_control / {label}")

    if isinstance(exception, urllib3.exceptions.ConnectTimeoutError):
        synopsis = f"Sentinel / {label} / {exception}"
        return OCIConnectionTimeoutEphemeralError(synopsis)

    elif isinstance(exception, oci.exceptions.ServiceError):
        target_service = exception.target_service
        operation_name = exception.operation_name
        code = exception.code
        status = exception.status
        message = exception.message

        synopsis = f"Sentinel / {label} / {target_service} / {operation_name} / {code} / {status} / {message}"

        if code in [error_code_conflict]:
            return ControlPlaneEphemeralError(synopsis)

        # OCI API throws this code for either of these cases.
        # We are assuming they are 100% not found.

        if code in [error_code_not_auth_or_not_found]:
            return OCINotFoundError(synopsis)

        if error_marker_no_capacity_in_region in message:
            synopsis = "Regional Capacity Issue / No resources are available for requested compute shape"
            return ProvisioningNoHostCapacityInRegionError(synopsis)

        if error_marker_no_capacity_in_ad in message:
            return ProvisioningNoHostCapacityError(synopsis)

        if error_invalid_shape_config in message:
            return ProvisioningNodeShapeConfigError(synopsis)

        return ControlPlaneError(synopsis)

    else:
        return exception
