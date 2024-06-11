from utils import Cmd


class PublicAccessStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class PublicAccessDecommissionStep(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')



class NginxIngressControllerInterface(object):
    """
    Note : class relies on the addon companion class for assuring nginx IC is installed.
    """
    pass


    @classmethod
    def generate_manifest(cls):
        pass

    @classmethod
    def generate_service_manifest(cls):
        pass

    @classmethod
    def generate_deployment_manifest(cls):
        pass

    @classmethod
    def make_manifest_substitutions(cls):
        pass

    @classmethod
    def apply_manifest(cls):
        pass

    @classmethod
    def delete_manifest(cls):
        pass

