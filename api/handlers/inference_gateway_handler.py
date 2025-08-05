from api.control_plane.digest import Digest
from api.handlers.abstract_handler import AbstractHandler
from api.handlers.inference_gateway_handlers.kong_consumer_handler import KongConsumerCommissionHandler, KongConsumerDecommissionHandler
from api.handlers.inference_gateway_handlers.kong_plugin_key_auth_handler import KongPluginKeyAuthCommissionHandler, KongPluginKeyAuthDecommissionHandler
from api.handlers.inference_gateway_handlers.kong_ingress_handler import KongIngressCommissionHandler, KongIngressDecommissionHandler
from api.handlers.secrets_handler import SecretsCommissionHandler, SecretsDecommissionHandler
from api.models import Deployment
import logging

logger = logging.getLogger("corrino")

class InferenceGatewayCommissionHandler(AbstractHandler):
    """
    Coordinates the deployment of all Kong inference gateway components.
    Returns True only after all subhandlers have completed successfully.
    """

    @classmethod
    def get_display_name(cls):
        return "inference_gateway"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.DEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Execute all Kong subhandlers in sequence:
        1. Secrets
        2. Kong Consumer
        3. Kong Plugin Key Auth  
        4. Kong Ingress
        
        Returns True only when all subhandlers complete successfully.
        """
        # Check if inference gateway is disabled
        if not cmd.is_using_inference_gateway():
            cmd.add_log("Inference gateway / disabled / skipping")
            return True
            
        try:
            # Execute Secrets handler
            cmd.add_log("Inference gateway / commissioning Secrets")
            secrets_result = SecretsCommissionHandler.handle_step(cmd)
            if not secrets_result:
                cmd.add_log("Inference gateway / Secrets / still in progress")
                return False
            cmd.add_log("Inference gateway / Secrets / completed")
            
            # Execute Kong Consumer handler
            cmd.add_log("Inference gateway / commissioning Kong Consumer")
            consumer_result = KongConsumerCommissionHandler.handle_step(cmd)
            if not consumer_result:
                cmd.add_log("Inference gateway / Kong Consumer / still in progress")
                return False
            cmd.add_log("Inference gateway / Kong Consumer / completed")
            
            # Execute Kong Plugin Key Auth handler
            cmd.add_log("Inference gateway / commissioning Kong Plugin Key Auth")
            plugin_result = KongPluginKeyAuthCommissionHandler.handle_step(cmd)
            if not plugin_result:
                cmd.add_log("Inference gateway / Kong Plugin Key Auth / still in progress")
                return False
            cmd.add_log("Inference gateway / Kong Plugin Key Auth / completed")
            
            # Execute Kong Ingress handler
            cmd.add_log("Inference gateway / commissioning Kong Ingress")
            ingress_result = KongIngressCommissionHandler.handle_step(cmd)
            if not ingress_result:
                cmd.add_log("Inference gateway / Kong Ingress / still in progress")
                return False
            cmd.add_log("Inference gateway / Kong Ingress / completed")
            
            # All subhandlers completed successfully
            cmd.add_log("Inference gateway / all components deployed successfully")
            return True
            
        except Exception as e:
            cmd.add_log(f"Inference gateway / error during deployment: {str(e)}")
            logger.exception(f"Error in inference gateway deployment: {e}")
            return False


class InferenceGatewayDecommissionHandler(AbstractHandler):
    """
    Coordinates the decommission of all Kong inference gateway components.
    Returns True only after all subhandlers have completed successfully.
    """

    @classmethod
    def get_display_name(cls):
        return "inference_gateway"

    @classmethod
    def get_nominal_deployment_state(cls, cmd: Digest) -> str:
        return Deployment.States.UNDEPLOYING

    @classmethod
    def handle_step(cls, cmd: Digest):
        """
        Execute all Kong subhandlers in reverse sequence for decommission:
        1. Secrets
        2. Kong Ingress (remove first)
        3. Kong Plugin Key Auth
        4. Kong Consumer (remove last)
        
        Returns True only when all subhandlers complete successfully.
        """
        # Check if inference gateway was disabled
        if not cmd.is_using_inference_gateway():
            cmd.add_log("Inference gateway / was disabled / skipping decommission")
            return True
            
        try:
            # Execute Secrets decommission handler
            cmd.add_log("Inference gateway / decommissioning Secrets")
            secrets_result = SecretsDecommissionHandler.handle_step(cmd)
            if not secrets_result:
                cmd.add_log("Inference gateway / Secrets decommission / still in progress")
                return False
            cmd.add_log("Inference gateway / Secrets / decommissioned")
            
            # Execute Kong Ingress decommission handler (remove first)
            cmd.add_log("Inference gateway / decommissioning Kong Ingress")
            ingress_result = KongIngressDecommissionHandler.handle_step(cmd)
            if not ingress_result:
                cmd.add_log("Inference gateway / Kong Ingress decommission / still in progress")
                return False
            cmd.add_log("Inference gateway / Kong Ingress / decommissioned")
            
            # Execute Kong Plugin Key Auth decommission handler
            cmd.add_log("Inference gateway / decommissioning Kong Plugin Key Auth")
            plugin_result = KongPluginKeyAuthDecommissionHandler.handle_step(cmd)
            if not plugin_result:
                cmd.add_log("Inference gateway / Kong Plugin Key Auth decommission / still in progress")
                return False
            cmd.add_log("Inference gateway / Kong Plugin Key Auth / decommissioned")
            
            # Execute Kong Consumer decommission handler (remove last)
            cmd.add_log("Inference gateway / decommissioning Kong Consumer")
            consumer_result = KongConsumerDecommissionHandler.handle_step(cmd)
            if not consumer_result:
                cmd.add_log("Inference gateway / Kong Consumer decommission / still in progress")
                return False
            cmd.add_log("Inference gateway / Kong Consumer / decommissioned")
            
            # All subhandlers completed successfully
            cmd.add_log("Inference gateway / all components decommissioned successfully")
            return True
            
        except Exception as e:
            cmd.add_log(f"Inference gateway / error during decommission: {str(e)}")
            logger.exception(f"Error in inference gateway decommission: {e}")
            return False