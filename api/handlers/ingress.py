from api.control_plane.cluster import ClusterInterface
from api.control_plane.digest import Digest
import logging

from api.handlers.abstract_handler import AbstractHandler
from api.models import Deployment

logger = logging.getLogger("corrino")

context = 'recipe_ingress'
manifest_type = 'deployment'
template_name = 'recipe_ingress_template.yaml'
raycluster_template_name = 'recipe_raycluster_ingress_template.yaml'

class PublicAccessCommissionHandler(AbstractHandler):
    """
    """

    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):

        if cmd.is_service_entrypoint_type_load_balancer() is True:
            cmd.add_log("Ingress / public service access / implemented via dedicated load balancer")
            return True

        if cmd.is_service_endpoint_enabled() is False:
            cmd.add_log("Ingress / public service access / disabled")
            return True
        
        if cmd.is_raycluster_mode():
            cmd.add_log("Ingress / raycluster mode is true / setting up one ingress for dashboard and one for the API endpoint")
            cmd.add_log(f"Ingress / creating service endpoint / {cmd.get_service_endpoint()}")
            cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
            cmd.set_template_name(context_key=context, name=raycluster_template_name)
            return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)
        else:
            cmd.add_log(f"Ingress / creating service endpoint / {cmd.get_service_endpoint()}")
            cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
            cmd.set_template_name(context_key=context, name=template_name)
            return ClusterInterface.apply_manifest_if_needed(cmd=cmd, context_key=context)


class PublicAccessDecommissionHandler(AbstractHandler):
    """
    """


    @classmethod
    def get_display_name(cls):
        return context

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):

        if cmd.is_service_endpoint_enabled() is False:
            return True

        # logger.debug(f'{cls.__name__}')
        if cmd.is_raycluster_mode():
            cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
            cmd.set_template_name(context_key=context, name=raycluster_template_name)
            return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)
        else:
            cmd.set_manifest_type(context_key=context, manifest_type=manifest_type)
            cmd.set_template_name(context_key=context, name=template_name)
            return ClusterInterface.delete_manifest_if_needed(cmd=cmd, context_key=context)

