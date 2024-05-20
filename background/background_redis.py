import logging
from django_rq import enqueue
from journal.models import Journal
logger = logging.getLogger("app")

# --------------------------------------------
# --------------------------------------------


class RedisBackgroundTaskManager(object):
    work_handlers = dict()

    @staticmethod
    def register_handler(event_kind, handler):
        """
        registers a specific handler function for the event 'kind'
        A kind is an arbitrary integer identifier.
        """
        RedisBackgroundTaskManager.work_handlers[event_kind] = handler


    @staticmethod
    def get_handler(event_kind):
        """
        returns the handler associated with the given kind integer identifier.
        """

        target = RedisBackgroundTaskManager.work_handlers.get(event_kind)
        if target:
            return target

        raise RuntimeError('unable to locate QueueManager for kind {}'.format(event_kind))


    @staticmethod
    def create_entry(cmd):
        queue_entry_id = Journal.create_entry(cmd=cmd)
        return queue_entry_id


    @staticmethod
    def update_entry(cmd):
        return Journal.update_entry(cmd=cmd)


    @staticmethod
    def enqueue_cmd(cmd):
        """
        Creates an entry in the app_queues table for the given command and
        queues the resulting queue entry ID (primary key) to Redis.
        """

        entry_id = Journal.create_entry(cmd=cmd)
        RedisBackgroundTaskManager.enqueue_redis_job(entry_id)
        return entry_id

    @staticmethod
    def enqueue_redis_job(queue_entry_id, schedule=None):
        """
        Enqueues the queue table entry ID (primary key) to Redis which will invoke
        the 'handle_redis_job' callback function immediately on the django 'rqworker' process.
        """

        # django_rq API call
        enqueue(handle_redis_job, [queue_entry_id])
        logging.info('queued entry {}'.format(queue_entry_id))


    @staticmethod
    def dispatch_entry(entry_id):
        """
        locates the app_queue table record matching the entry ID and dispatches it.
        """

        try :
            entry = Journal.get_entry(entry_id)
            cmd = entry.get_cmd()
            RedisBackgroundTaskManager.dispatch_cmd(cmd)

        except Exception as ex:
            logger.exception(ex)


    @staticmethod
    def dispatch_all_active_entries():
        """
        dispatches all active entries in the app_queue table.
        """

        try :
            for entry in Journal.get_active_entries():
                cmd = entry.get_cmd()
                RedisBackgroundTaskManager.dispatch_cmd(cmd)

        except Exception as ex:
            logger.exception(ex)


    @staticmethod
    def dispatch_cmd(cmd):
        """
        Locates the handler for the given command 'kind' and passes the command
        to that specific handler.
        """

        handler = RedisBackgroundTaskManager.get_handler(cmd.get_kind())

        if handler:
            handler(cmd)
        else:
            raise RuntimeError('unexpected kind: {}'.format(cmd))



def handle_redis_job(entry_id_list):
    """
    Single entrypoint for Redis job callbacks.  The 'enqueue_redis_job' method pushes
    a list of entry IDs which are in fact queue table primary keys.  Finds the queue table
    entry and dispatches it.
    """

    try:
        for entry_id in entry_id_list:
            logging.info('entry {} received from redis default queue'.format(entry_id))
            RedisBackgroundTaskManager.dispatch_entry(entry_id)

    except Exception as ex:
        logger.exception(ex)

