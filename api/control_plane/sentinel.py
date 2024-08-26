import logging
import time
import oci
import urllib3

from api.exceptions import ControlPlaneEphemeralError, ControlPlaneError

logger = logging.getLogger("corrino")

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

    if isinstance(exception, urllib3.exceptions.ConnectTimeoutError):

        synopsis = f'{label} / {exception}'
        return ControlPlaneEphemeralError(synopsis)

    elif isinstance(exception, oci.exceptions.ServiceError):

        target_service = exception.target_service
        operation_name = exception.operation_name
        code = exception.code
        status = exception.status
        message = exception.message
        # ts = exception.timestamp

        synopsis = f'{label} / {target_service} / {operation_name} / {code} / {status} / {message}'

        # We had this case for odd oke work requests ... but it appears they do get deleted at some point
        # if label in ['get_oke_work_request']:
        #     if target_service in ['container_engine']:
        #         if code in ['NotAuthorizedOrNotFound']:
        #             return ControlPlaneEphemeralError(synopsis)

        return ControlPlaneError(synopsis)

    return exception
