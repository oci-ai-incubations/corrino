# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
# ----------------------------------
# Performance Decorator
# ----------------------------------
import logging
import time

logger = logging.getLogger("corrino")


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
                logger.info(f"{label} -> {elapsed:.2f} seconds")

            # if emit_metric is True:
            #     put_performance_metric(get_monitoring_client(), consumer=streaming_consumer_instance_name, method=label, time_lapsed=elapsed)  # noqa: E501

            return response

        return wrapper

    return decorator
