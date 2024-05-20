import logging

from background_task import background
from journal.models import Journal

logger = logging.getLogger("app")
sleep_cycle_in_seconds = 2


class BackgroundTaskManager(object):

    """
    Manager for generic 'django4-background-tasks' package
    See https://django4-background-tasks.readthedocs.io/en/latest/#
    """

    work_handlers = {}

    @classmethod
    def register_handler(cls, event_kind, handler):
        """
        registers a specific handler function for the event 'kind'
        A kind is an arbitrary integer identifier.
        """
        cls.work_handlers[event_kind] = handler


    @classmethod
    def get_handler(cls, event_kind):
        """
        returns the handler associated with the given kind integer identifier.
        """

        target = cls.work_handlers.get(event_kind)
        if target:
            return target

        raise RuntimeError('unable to locate QueueManager for kind {}'.format(event_kind))


    @classmethod
    def schedule_task(cls, cmd):
        """
        Creates an entry in the app_queues table for the given command and
        queues the resulting queue entry ID (primary key) to Redis.
        """

        if cmd.get_key() is None:
            RuntimeError('command must be persisted as a journal before it can be enqueued')

        # FIXME - transactionally change state from active to scheduled

        Journal.update_cmd_scheduled(cmd=cmd)
        background_journal_entry_processor(cmd.get_key())


    # TODO - enable this code if a sweep is needed in the future
    # @classmethod
    # def dispatch_scheduled_tasks(cls):
    #     """
    #     dispatches all active entries in the app_queue table.
    #     """
    #
    #     try:
    #         # FIXME - change this so that it is ACID safe for locking a
    #         #  scheduled task by transactionally changing state
    #         for entry in Journal.get_scheduled_entries():
    #             cmd = entry.get_cmd()
    #             cls.invoke_handler(cmd)
    #
    #     except Exception as ex:
    #         logger.exception(ex)

    @classmethod
    def invoke_handler(cls, cmd):
        """
        Locates the handler for the given command 'kind' and passes the command
        to that specific handler.
        """

        handler = cls.get_handler(cmd.get_kind())

        if handler:
            handler(cmd)
        else:
            raise RuntimeError('unexpected kind: {}'.format(cmd))


@background()
def background_journal_entry_processor(entry_id):
    """
    This method is called to submit a Journal for @background task execution.  It is also the callback
    function that is used by task processing app to actually perform the task execution.
    """

    try:
        entry = Journal.get_entry(entry_id)

        if entry.state == Journal.States.SCHEDULED:
            cmd = entry.get_cmd()
            cmd.add_log('executing in background')
            # FIXME - transactionally change from scheduled to active
            Journal.update_cmd_active(cmd=cmd)
            BackgroundTaskManager.invoke_handler(cmd)

        else:
            logger.error(f'background task / invalid state / journal must be in {Journal.States.SCHEDULED} state')

    except Exception as ex:
        logger.exception(ex)

