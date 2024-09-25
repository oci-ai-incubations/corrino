import logging
import time
import oci
import urllib3

from api.exceptions import ControlPlaneError, ProvisioningNoHostCapacityError, \
    ProvisioningNodeShapeConfigError, ControlPlaneEphemeralError, OCINotFoundError

logger = logging.getLogger("corrino")

error_marker_no_capacity_in_ad ="Node shape is unavailable in subnet availability domain"
error_invalid_shape_config = "Invalid ShapeConfig"
error_code_conflict = "Conflict"
error_code_not_auth_or_not_found = "NotAuthorizedOrNotFound"

def control_plane_sentinel(label: str):
    """
    Decorator to capture function performance metrics AND intercept exceptions for specialized handling
    """

    def decorator(func):
        def wrapper(*args, **kwargs):

            start = time.perf_counter()

            response = None
            exception_response = None

            try:
                response = func(*args, **kwargs)

            except Exception as exception:
                exception_response = handle_exception(label, exception)

            end = time.perf_counter()
            elapsed = end - start

            logger.debug('Performance / {} -> {:.2f} seconds'.format(label, elapsed))

            if exception_response is not None:
                raise exception_response

            return response

        return wrapper
    return decorator


def handle_exception(label, exception):
    """
     for cases where we need to re-characterize an exception for flow-of-control purposes
     or clean up an exception's presentation before it gets added to the command log.
    """

    logger.warning(f'Sentinel / {label}')
    # logger.warning(f'Sentinel / {exception}')

    if isinstance(exception, urllib3.exceptions.ConnectTimeoutError):

        synopsis = f'Sentinel / {label} / {exception}'
        return ControlPlaneEphemeralError(synopsis)

    elif isinstance(exception, oci.exceptions.ServiceError):

        target_service = exception.target_service
        operation_name = exception.operation_name
        code = exception.code
        status = exception.status
        message = exception.message
        ts = exception.timestamp

        synopsis = f'Sentinel / {label} / {target_service} / {operation_name} / {code} / {status} / {message}'

        if code in [error_code_conflict]:
            return ControlPlaneEphemeralError(synopsis)

        # OCI API throws this code for either of these cases.
        # We are assuming they are 100% not found.

        if code in [error_code_not_auth_or_not_found]:
            return OCINotFoundError(synopsis)

        if error_marker_no_capacity_in_ad in message:
            return ProvisioningNoHostCapacityError(synopsis)

        if error_invalid_shape_config in message:
            return ProvisioningNodeShapeConfigError(synopsis)

        return ControlPlaneError(synopsis)

    else:
        return exception
