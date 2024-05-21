# ----------------------------------
# Performance Decorator
# ----------------------------------
import logging
import time

logger = logging.getLogger("app")

def performance(label: str, log_info=True, emit_metric=False):
    """
    Decorator to capture function performance metrics
    """

    def decorator(func):
        def wrapper(*args, **kwargs):
            start = time.perf_counter()
            response = func(*args, **kwargs)
            end = time.perf_counter()
            elapsed = end - start

            if log_info is True:
                logger.info('performance / {} / {:.2f} seconds'.format(label, elapsed))

            # if emit_metric is True:
            #     put_performance_metric(get_monitoring_client(), consumer=streaming_consumer_instance_name, method=label, time_lapsed=elapsed)

            return response

        return wrapper
    return decorator

