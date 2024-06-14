from utils import Cmd


class RecipeServiceHandler(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class RecipeJobHandler(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class RecipeJobWaitForCompletionHandler(object):
    """
    """
    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class RecipeServiceDecommissionHandler(object):
    """
    """

    @classmethod
    def handle_step(cls, cmd: Cmd):
        cmd.add_log(f'{cls.__name__} /')


class K8sRecipeInterface(object):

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

    @classmethod
    def get_pod_logs(cls):
        pass

    @classmethod
    def eval_manifest_status(cls):
        pass

    @classmethod
    def eval_pod_status(cls):
        pass

    @classmethod
    def eval_services_status(cls):
        pass


