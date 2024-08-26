from api.cmd import CorrinoCmd
from api.exceptions import *
from api.handlers import *
from api.handlers.recipe_job_cleanup_handlers import CleanupJobMonitoringHandler
from api.handlers.recipe_service_handlers import RecipeServiceMonitoringHandler
from api.models import Deployment
from utils import JsonUtil
from django.conf import settings
import logging
import threading
import time
import urllib3

logger = logging.getLogger("corrino")

controller = {
    "name" : "",
    "handler" : ""
}


handlers = {
    "deploy_node_resources": NodePoolHandler,
    "deploy_addons": AddonHandler,
    "deploy_recipe_service": RecipeServiceDeployHandler,
    "deploy_recipe_job": RecipeJobDeployHandler,
    "deploy_cleanup_job": RecipeCleanupJobHandler,
    "deploy_public_access": PublicAccessHandler,
    "deploy_load_balancing": LoadBalancingHandler,
    "monitor_recipe_service": RecipeServiceMonitoringHandler,
    "monitor_recipe_job": RecipeJobMonitoringHandler,
    "monitor_cleanup_job": CleanupJobMonitoringHandler,
    "decommission_public_access": PublicAccessDecommissionHandler,
    "decommission_recipe_service": RecipeServiceDecommissionHandler,
    "decommission_recipe_job": RecipeJobDecommissionHandler,
    "decommission_cleanup_job": CleanupJobDecommissionHandler,
    "decommission_addons": AddonDecommissionHandler,
    "decommission_node_resources": NodePoolDecommissionHandler,
    "decommission_load_balancing": LoadBalancingDecommissionHandler,
}

# service_commission_steps = [
#     "deploy_node_resources",
#     # "deploy_addons",
#     "deploy_recipe_service",
#     # "deploy_public_access",
#     # "deploy_load_balancing",
#     "monitor_recipe_service",
# ]

service_commission_steps = [
    {"name": "deploy_node_resources", "state": "-"},
    {"name": "deploy_recipe_service", "state": "-"},
    {"name": "monitor_recipe_service", "state": "-"},
]

# service_decommission_steps = [
#     # "decommission_load_balancing",
#     # "decommission_public_access",
#     "decommission_recipe_service",
#     "decommission_node_resources",
#     # "decommission_addons",
# ]

service_decommission_steps = [
    {"name": "decommission_recipe_service", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

# job_commission_steps = [
#     "deploy_node_resources",
#     # "deploy_addons",
#     "deploy_recipe_job",
#     "monitor_recipe_job",
#     "deploy_cleanup_job",
#     "monitor_cleanup_job",
#     "decommission_recipe_job",
#     "decommission_cleanup_job",
#     "decommission_node_resources",
#     # "decommission_addons",
# ]

job_commission_steps = [
    {"name": "deploy_node_resources", "state": "-"},
    {"name": "deploy_recipe_job", "state": "-"},
    {"name": "monitor_recipe_job", "state": "-"},
    {"name": "deploy_cleanup_job", "state": "-"},
    {"name": "monitor_cleanup_job", "state": "-"},
    {"name": "decommission_recipe_job", "state": "-"},
    {"name": "decommission_cleanup_job", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

# job_decommission_steps = [
#     "decommission_recipe_job",
#     "decommission_cleanup_job",
#     "decommission_node_resources",
#     # "decommission_addons",
# ]

job_decommission_steps = [
    {"name":"decommission_recipe_job", "state":"-"},
    {"name": "decommission_cleanup_job", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

import hashlib


class ControlPlaneManager(object):

    # @classmethod
    # def create_deployment_old(cls, recipe):
    #
    #     uuid = cls.get_recipe_md5_hash(recipe[CorrinoCmd.recipe_key_deployment_name])
    #     command = cls.create_new_command(directive='commission', recipe=recipe, uuid=uuid)
    #     return command

    @classmethod
    def create_deployment(cls, recipe):

        uuid = cls.get_recipe_md5_hash(recipe[CorrinoCmd.recipe_key_deployment_name])
        command = cls.create_new_command(directive='commission', recipe=recipe, uuid=uuid)
        return command


    @classmethod
    def get_recipe(cls, uuid) -> CorrinoCmd:

        deployment = Deployment.objects.get(uuid=uuid)
        return CorrinoCmd(deployment.command)


    # @classmethod
    # def commission_recipe_old(cls, uuid):
    #
    #     results = Deployment.objects.get(uuid=uuid)
    #     command = cls.update_command_directive(command=results.get_cmd(), directive='commission')
    #     return command
    #
    #
    # @classmethod
    # def decommission_recipe_old(cls, uuid):
    #
    #     results = Deployment.objects.get(uuid=uuid)
    #     command = cls.update_command_directive(command=results.get_cmd(), directive='decommission')
    #     return command


    @classmethod
    def commission_recipe(cls, uuid):

        results = Deployment.objects.get(uuid=uuid)
        command = cls.update_directive(command=results.get_cmd(), directive='commission')
        return command


    @classmethod
    def decommission_recipe(cls, uuid):

        results = Deployment.objects.get(uuid=uuid)
        command = cls.update_directive(command=results.get_cmd(), directive='decommission')
        return command


    # @classmethod
    # def create_new_command_old(cls, directive, recipe, uuid):
    #
    #     # create a new command and initialize it with the public (aka contract)
    #     # form of the recipe.  this acceptable step adds several internal key/value
    #     # pairs to the recipe to facilitate downstream processing.
    #
    #     command = CorrinoCmd(kind='recipe-1.0.0')
    #     command.accept_contract_recipe(recipe)
    #
    #     command.add_data('uuid', uuid)
    #     command.add_data('recipe_directive', directive)
    #     command.add_data('compartment_id', settings.COMPARTMENT_ID)
    #     command.add_data('oke_cluster_id', settings.OKE_CLUSTER_ID)
    #     command.add_data('region_name', settings.REGION_NAME)
    #
    #     command.add_log(f'Command / initializing')
    #     command.add_log(f'Canonical / name assignment / {command.get_canonical_name()} ')
    #     command.add_log(f'Directive / {directive} / executing ')
    #
    #     # currently both commission and decommission steps are stored on the Command.
    #     # this is likely to change shortly.
    #
    #     if command.is_recipe_job_mode():
    #         command.add_data('commission_steps', job_commission_steps)
    #         command.add_data('decommission_steps', job_decommission_steps)
    #     else:
    #         command.add_data('commission_steps', service_commission_steps)
    #         command.add_data('decommission_steps', service_decommission_steps)
    #
    #     Deployment.create_entry(cmd=command, uuid=uuid)
    #     return command

    @classmethod
    def create_new_command(cls, directive, recipe, uuid):

        # create a new command and initialize it with the public (aka contract)
        # form of the recipe.  this acceptable step adds several internal key/value
        # pairs to the recipe to facilitate downstream processing.

        command = CorrinoCmd(kind='recipe-1.0.1')
        command.accept_contract_recipe(recipe)

        command.add_data('uuid', uuid)
        command.set_directive(directive)
        command.add_data('compartment_id', settings.COMPARTMENT_ID)
        command.add_data('oke_cluster_id', settings.OKE_CLUSTER_ID)
        command.add_data('region_name', settings.REGION_NAME)

        command.add_log(f'Command / initializing')
        command.add_log(f'Canonical / name assignment / {command.get_canonical_name()} ')
        command.add_log(f'Directive / {directive} / executing ')

        if command.is_recipe_job_mode():
            if command.is_directive_commission():
                command.set_steps(job_commission_steps)
            else:
                command.set_steps(job_decommission_steps)
        else:
            if command.is_directive_commission():
                command.set_steps(service_commission_steps)
            else:
                command.set_steps(service_decommission_steps)

        Deployment.create_entry(cmd=command, uuid=uuid)
        return command

    @classmethod
    def is_directive_commission(cls, directive):
        return directive == 'commission'


    # @classmethod
    # def get_directive_steps(cls, command: CorrinoCmd):
    #     directive = command.get_data('recipe_directive', required=True)
    #
    #     if cls.is_directive_commission(directive):
    #         return command.get_data('commission_steps')
    #
    #     return command.get_data('decommission_steps')
    #

    # @classmethod
    # def update_command_directive(cls, command, directive):
    #     """
    #     Set the directive AND set state to active.
    #     This can be used to resume from state = 'error'
    #     """
    #
    #     try:
    #         ControlPlaneLeaseManager.acquire_lease(command)
    #         current_directive = command.get_data('recipe_directive')
    #
    #         if current_directive != directive:
    #             command.add_data('recipe_directive', directive)
    #             command.add_log(f'Directive / {directive} / executing ')
    #             Deployment.update_cmd_active(cmd=command)
    #         else:
    #             command.add_log(f'Directive / {directive} / unchanged')
    #             Deployment.update_cmd_active(cmd=command)
    #
    #         return command
    #
    #     finally:
    #         ControlPlaneLeaseManager.discard_lease(command)

    @classmethod
    def update_directive(cls, command: CorrinoCmd, directive):

        try:
            ControlPlaneLeaseManager.acquire_lease(command)
            command.set_directive(directive)
            command.cancel_active_or_pending_steps()

            if command.is_recipe_job_mode():
                if command.is_directive_commission():
                    command.add_steps(job_commission_steps)
                else:
                    command.add_steps(job_decommission_steps)
            else:
                if command.is_directive_commission():
                    command.add_steps(service_commission_steps)
                else:
                    command.add_steps(service_decommission_steps)

            Deployment.update_cmd_active(cmd=command)
            return command

        finally:
            ControlPlaneLeaseManager.discard_lease(command)

    @classmethod
    def delete_deployment(cls, uuid):
        """
        Delete the deployment if not busy.
        """

        deployment = Deployment.objects.get(uuid=uuid)
        command = deployment.get_cmd()

        try:
            ControlPlaneLeaseManager.acquire_lease(command)

            # TODO: add restrictions on whether a deployment is deletable
            # TODO: what if state in active, etc?  Sh

            if deployment.is_state_active():
                logger.warning(f'deleting active deployment / {uuid}')

            deployment.delete()

        finally:
            ControlPlaneLeaseManager.discard_lease(command)


    @classmethod
    def get_recipe_md5_hash(cls, recipe):
        return hashlib.md5(recipe.encode('utf-8')).hexdigest()


    @classmethod
    def process_active_deployments(cls):
        """
        This is the background processing entry point.
        Selects all deployments that are in 'active' state.
        For each deployment, process.
        """

        # FIXME Deployment model has different enumeration of states -- fix me

        entries = Deployment.get_active_entries()
        for entry in entries:
            command = entry.get_cmd()

            try:
                cls.process_active_deployment(command=command)
                # Deployment.update_cmd_completed(cmd=command)

            except ControlPlaneEphemeralError as ephemeral:
                logger.warning(ephemeral)

            except ControlPlaneError as error:
                logger.warning(error)
                command.log_error(error)
                Deployment.update_cmd_failed(command)

            except Exception as e:
                logger.exception(e)
                command.log_error(e)
                Deployment.update_cmd_failed(command)

    @classmethod
    def process_active_deployment(cls, command: CorrinoCmd):
        """
        Acquire the deployment.
        An error is returned to caller if lease acquisition fails.
        """

        try:
            ControlPlaneLeaseManager.acquire_lease(command)
            cls.process_acquired_deployment(command)

        # any exit from this routine should
        # assure that leases are discarded

        finally:
            ControlPlaneLeaseManager.discard_lease(command)


    @classmethod
    def process_acquired_deployment(cls, command: CorrinoCmd):
        """
        We have the deployment lease and the Deployment will be in active mode.
        Proceed down the steps list for directive.
        Every step (handler) has the change to evaluate current state.
        If a step returns True, it has completed its job, otherwise False means
        it needs time to finish.  Check again later!
        """

        try:
            directive = command.get_directive()
            steps = command.get_steps()

            for step in steps:

                if command.is_step_done(step) or command.is_step_canceled(step):
                    continue

                logger.info(f'Step / {command.get_canonical_name()} / {command.get_uuid()} / {step}')
                handler = handlers.get(command.get_step_name(step))

                # the handler contract:
                # return True if the step is completed and the control plane is free to move forward
                # Otherwise a handler returning False means the step is still active, in which case
                # the CP suspends any further processing of this deployment in this thread.

                if handler.handle_step(cmd=command) is True:
                    logger.debug(f'Deployment / {handler.get_display_name()} / completed')
                    command.set_step_done(step)
                else:
                    command.set_step_active(step)

                # the deployment contains the entire record for any given recipe.  It must be persisted
                # after each handler call to be sure updates are durably persisted.

                Deployment.update_entry(command)
                ControlPlaneLeaseManager.reacquire_lease(command)

                # if the current step is still active (pending) proceed no further.

                if command.is_step_active(step):
                    return

            # IFF all step handlers reported True, the command should be marked as completed

            command.log_success(f'Directive / {directive} / completed')
            Deployment.update_cmd_completed(command)


        # any exit from this routine should assure the
        # command changes have been persisted to the database.

        finally:
            Deployment.update_entry(command)


    # @classmethod
    # def process_acquired_deployment(cls, command: CorrinoCmd):
    #     """
    #     We have the deployment lease and the Deployment will be in active mode.
    #     Proceed down the steps list for directive.
    #     Every step (handler) has the change to evaluate current state.
    #     If a step returns True, it has completed its job, otherwise False means
    #     it needs time to finish.  Check again later!
    #     """
    #
    #     # TODO: we should only be processing ACTIVE deployments here ... be sure that is the case.
    #     # TODO: confirm that if Directive changes we reset the Deployment state to ACTIVE.
    #
    #     try:
    #         directive = command.get_data('recipe_directive', required=True)
    #         steps = cls.get_directive_steps(command=command)
    #
    #         for step_name in steps:
    #             logger.info(f'Step / {command.get_canonical_name()} / {command.get_uuid()} / {step_name}')
    #
    #             # command.add_log(f' CP / {step_name}')
    #             handler = handlers.get(step_name)
    #
    #             if handler is None:
    #                 raise ControlPlaneError(f'{step_name} / handler not found')
    #
    #             # the handler contract:
    #             # return True if the step is completed and the control plane is free to move forward.from
    #             # Otherwise a handler returning False means the step is still pending, in which case
    #             # the CP suspends any further processing of this deployment in this thread.
    #
    #             is_step_completed = handler.handle_step(cmd=command)
    #             if is_step_completed is not None and is_step_completed is False:
    #                 logger.debug(f'Step / {handler.get_display_name()} / pending')
    #                 return
    #
    #             logger.debug(f'Step / {handler.get_display_name()} / completed')
    #
    #             # the deployment contains the entire record for any given recipe.  It must be persisted
    #             # after each handler call to be sure updates are durably persisted.
    #
    #             Deployment.update_entry(command)
    #             ControlPlaneLeaseManager.reacquire_lease(command)
    #
    #         # IFF all step handlers reported True, the command should be marked as completed
    #
    #         command.log_success(f'Directive / {directive} / completed')
    #         Deployment.update_cmd_completed(command)
    #
    #
    #     # any exit from this routine should assure the
    #     # command changes have been persisted to the database.
    #
    #     finally:
    #         Deployment.update_entry(command)
    #         # logger.debug(f'canonical / {command.get_canonical_name()} / {command.get_uuid()} / --')
    #

class ControlPlaneLeaseManager(object):

    local_leases = {}


    """
    only one process can actively process a deployment at a time.
    A lease is a deployment table column with a random UUID generated by the worker thread.
    An expiration date is returned.

    If acquired:
        the worker thread can proceed with a pass at processing the command steps.
        the worker thread updates the deployment in DB with new data, logs etc.
        the deployment update has a side effect of renewing the lease.

    Timeouts:
        if an API or other time-out occurs, the worker records
        the state and relinquishes the deployment (discards the lease).
        That allows another process thread to acquire and try again at a later point in time.

    Errors:
        if an error is encountered, the worker records state as 'error' and relinquishes the deployment (discards the lease).
        The user must examine the problem, fix it and then clear the deployment state back to 'active'.
        In that case, the deployment will be eligible to resume where it left off.

    After completing a pass:
        the worker thread should explicitly discard the deployment.

    Abandoned leases:
        If a worker thread fails to release a deployment, another thread can acquire the deployment after the expiration
        time period has elapsed.
    """

    @classmethod
    def acquire_lease(cls, command: CorrinoCmd):

        ident = threading.get_ident()
        uuid = command.get_data('uuid', required=True)
        current_holder = cls.local_leases.get(uuid)

        if current_holder is None:
            cls.local_leases[uuid] = ident
            return

        if current_holder == ident:
            return

        raise LeaseBusyError(f'unable to acquire lease / {uuid} ')


    @classmethod
    def reacquire_lease(cls, command: CorrinoCmd):
        """
        called when we already have the lease (or at least had it at one point.
        simply confirms this thread is the owner and extends the expiration time out.
        """

        cls.acquire_lease(command)


    @classmethod
    def discard_lease(cls, command: CorrinoCmd):
        """
        """

        ident = threading.get_ident()
        uuid = command.get_data('uuid', required=True)
        current_holder = cls.local_leases.get(uuid)

        if current_holder is None:
            return

        if current_holder == ident:
            del cls.local_leases[uuid]
            return

        raise LeaseCollisionError(f'unable to discard lease / another thread owns it !! / {uuid} ')


    @classmethod
    def reclaim_lease_orphans(cls):
        """
        Selects all deployments that are in LEASED state but with an expired lease.
        This should rarely (hopefully never) take place
        """
        # TODO implement me (only required if we run more than one kubernetes pod replica)
        # TODO in that case, the lease logic has to be implemented via database mutex pattern.
        pass


class ControlPlaneBackgroundProcessor(object):
    """
    Runs a background thread to process deployments that are in active state.
    """

    thread = None
    passes = 0

    @classmethod
    def init(cls):
        logger.info('background processing initiated')
        cls.thread = threading.Thread(target=cls.entry_point, daemon=True)
        cls.thread.start()

    @classmethod
    def entry_point(cls):
        try:
            while True:
                cls.passes += 1
                time.sleep(int(settings.CP_BACKGROUND_INTERVAL_SECONDS))
                ControlPlaneManager.process_active_deployments()

                if cls.passes % 100 == 0:
                    logger.info(f'background cycles / {cls.passes}')

        except Exception as ex:
            logger.exception(ex)

    @classmethod
    def init_in_development_mode(cls):
        """
        Normally we want background processing to happen in its own Pod as part of production.
        During development, enabling these two settings will run it within the DRF Django server.
        In production, we run a Django command executed in a dedicated Pod.  See background_processor.py.
        """
        if settings.DEVELOPER_MODE and settings.CP_BACKGROUND_PROCESSING_ENABLED:
            cls.init()


class ControlPlaneValidator(object):

    @classmethod
    def validate(cls):

        cls.validate_steps_list(service_commission_steps)
        cls.validate_steps_list(service_decommission_steps)
        cls.validate_steps_list(job_commission_steps)
        cls.validate_steps_list(job_decommission_steps)

    @classmethod
    def validate_steps_list(cls, steps_list):

        for step in steps_list:
            handler_name = CorrinoCmd.get_step_name(step)
            if handlers.get(handler_name) is None:
                raise ControlPlaneError(f'handler implementation not found / {handler_name}')


ControlPlaneValidator.validate()
ControlPlaneBackgroundProcessor.init_in_development_mode()