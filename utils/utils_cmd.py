import datetime
import fileinput
import logging
import json

from utils.utils_json_encoder import CustomJSONEncoder

logger = logging.getLogger("corrino")


# -------------------------------------
# -------------------------------------

class Cmd(object):

    def __init__(self, iterable=(), **kwargs):
        self.kind = 'unknown'
        self.key = None
        self.data = {}
        self.log = []
        self.__dict__.update(iterable, **kwargs)

    def __str__(self):
        return self.__class__.__name__ + ' > ' + str(self.__dict__)

    def __eq__(self, other):
        if isinstance(other, Cmd):
            return self.data.__eq__(other.data) and self.log.__eq__(other.log)
        return False

    def get_dict(self):
        return self.__dict__

    '''
    Identity
    '''

    def get_kind(self):
        return self.kind

    def set_key(self, key):
        self.key = key

    def get_key(self):
        return self.key

    '''
    Data 
    '''

    def add_data(self, key: str, value: any):
        self.data[key] = value
        return value

    def add_context_data(self, context_key: str, data_key: str, value: any):
        context_dict = self.data.get(context_key)
        if context_dict is None:
            context_dict = {}
            self.data[context_key] = context_dict

        context_dict [data_key] = value
        return value

    def get_data(self, key: str, required=False, default=None):
        data = self.data.get(key, default)
        if required and not data:
            raise RuntimeError('required data "{}" not found'.format(key))
        return data

    def get_context_data(self, context_key:str, data_key: str, required=False, default=None):
        context_dict = self.data.get(context_key)
        if context_dict is None:
            raise RuntimeError(f'context_key {context_key} was not found in Cmd data')

        data = context_dict.get(data_key, default)
        if required and not data:
            raise RuntimeError('required data "{}" not found'.format(data_key))
        return data

    def del_data(self, key: str):
        if self.data.get(key) is not None:
            deleted = self.data[key]
            del self.data[key]
            return deleted


    def get_bool_data(self, key: str, required=False, default=None):
        value = self.get_data(key, required, default)
        if isinstance(value, bool):
            return value

        return eval(value)

    '''
    Support
    '''

    def declare_support(self, supported=True):
        self.add_data("response", True)
        self.add_data("supported", supported)

    def is_supported(self):
        return self.get_data('supported', False)

    ''' 
    Logging
    '''

    def log_success(self, log=None):
        self.add_data("success", True)
        if log:
            self.add_log(log)

    def is_success(self):
        return self.get_data("success", default=False)

    def log_error(self, log=None):
        self.add_data("error", True)
        if log:
            self.add_log(f'ERROR: {log}')

    def is_error(self):
        return self.get_data("error", default=False)

    @classmethod
    def get_now_timestamp(cls):
        return datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')


    def add_log(self, log: str, area=None, focus=None, aggregate_duplicates=True):
        """
        add log entry.
        If aggregate_duplicates is True:
            And the last logged message is identical, increment a counter attribute
            in lieu of adding duplicate logs.
        """

        # ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')
        ts = self.get_now_timestamp()
        log_entry = {'ts': ts, "msg": log}

        is_aggregate = False
        if aggregate_duplicates:
            if len(self.log):
                last_entry =  self.log[-1]
                msg = last_entry.get("msg")
                count = last_entry.get("count")

                if msg == log:
                    count = 2 if count is None else count + 1
                    log_entry["count"] = count
                    is_aggregate = True

        if area:
            log_entry['area'] = area

        if focus:
            log_entry['focus'] = focus

        if is_aggregate:
            self.log[-1] = log_entry
        else:
            self.log.append(log_entry)


    # def add_log(self, log: str, area=None, focus=None):
    #     log_entry = {'ts': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f'), "msg": log}
    #
    #     if area:
    #         log_entry['area'] = area
    #
    #     if focus:
    #         log_entry['focus'] = focus
    #
    #     self.log.append(log_entry)

    # def add_log(self, log: str):
    #     timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')
    #     self.log.append(f'{timestamp} {log}')

    def get_logs(self):
        return self.log

# -------------------------------------

# serialize Commands as a simple dict

def obj_dict(obj):
    return obj.__dict__

class CmdUtil(object):

    @staticmethod
    def to_command(json_data: str) -> Cmd:
        command = Cmd(json.loads(json_data))
        # logger.debug('cmd decoded: {}'.format(json_data))
        return command

    @staticmethod
    def to_json(command: Cmd) -> str:
        json_data = json.dumps(command, indent=2, cls=CustomJSONEncoder)
        # json_data = json.dumps(command, indent=2, default=obj_dict)
        # logger.debug('cmd encoded: {}'.format(json_data))
        return json_data


# -------------------------------------

class CmdSource(object):
    """
    points at a source such as a file, cloud object store, etc.
    """
    files = tuple()
    directories = tuple()
    stream = None
    object_store = None
    redis_queue = None

    def __init__(self, file=None, files=None, directory=None, redis_queue=None):
        self.file = file
        self.files = files
        self.directory = directory
        self.redis_queue = redis_queue

    def feed(self, func):

        logging.debug("feeding...")

        if self.file is not None:
            with fileinput.FileInput(files=self.file) as f:
                for line in f:
                    func(line)
            return

        if self.files is not None:
            with fileinput.FileInput(files=self.files) as f:
                func(f)
            return

        if self.directories is not None:
            with fileinput.FileInput(files=self.directories) as f:
                func(f)
            return

        with fileinput.input(files=()) as f:
            for line in f:
                func(line)
        return


