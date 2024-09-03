from api.handlers.abstract_handler import AbstractHandler
from utils import Cmd



class PublicAccessHandler(AbstractHandler):

    @classmethod
    def get_display_name(cls):
        return 'ingress'

    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        pass


class PublicAccessDecommissionHandler(AbstractHandler):

    @classmethod
    def get_display_name(cls):
        return 'ingress'

    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        pass



# class NginxIngressControllerInterface(object):
#     """
#     Note : class relies on the addon companion class for assuring nginx IC is installed.
#     """
#     pass
#
#
#     @classmethod
#     def generate_manifest(cls):
#         pass
#
#     @classmethod
#     def generate_service_manifest(cls):
#         pass
#
#     @classmethod
#     def generate_deployment_manifest(cls):
#         pass
#
#     @classmethod
#     def make_manifest_substitutions(cls):
#         pass
#
#     @classmethod
#     def apply_manifest(cls):
#         pass
#
#     @classmethod
#     def delete_manifest(cls):
#         pass
#
