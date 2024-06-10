from utils import Cmd


class NodeStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class NodeDecomStep(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')



class OCINodeInterface(object):

    @classmethod
    def check_pool_status(cls):
        pass

    @classmethod
    def create_node_pool(cls):
        pass

    @classmethod
    def delete_node_pool(cls):
        pass

    @classmethod
    def scale_node_pool_up(cls):
        pass

    @classmethod
    def scale_node_pool_down(cls):
        pass

    @classmethod
    def check_shape_capacity(cls):
        pass

    @classmethod
    def check_shape_availability(cls):
        pass

