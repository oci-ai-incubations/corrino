from api.control_plane.handlers.addon_handlers import AddonStep, AddonDecommissionStep
from api.control_plane.handlers.handler_exceptions import ControlPlaneError
from api.control_plane.handlers.ingress_handlers import PublicAccessStep, PublicAccessDecommissionStep
from api.control_plane.handlers.load_balancing_handlers import LoadBalancingStep, LoadBalancingDecommissionStep
from api.control_plane.handlers.node_pool_handlers import NodePoolStep, NodePoolDecommissionStep
from api.control_plane.handlers.recipe_handlers import RecipeServiceStep, RecipeServiceDecommissionStep, RecipeJobStep, \
    RecipeJobWaitForCompletionStep
from api.control_plane.handlers.storage_handlers import OutputStorageStep, OutputStorageDecommissionStep
from journal.models import Journal
from utils import Cmd, CmdUtil
from django.conf import settings
import logging

from utils.utils_json import JsonUtil

logger = logging.getLogger("app")

handlers = {
    "provision_node_resources": NodePoolStep,
    "provision_output_storage": OutputStorageStep,
    "deploy_addons": AddonStep,
    "deploy_recipe_service": RecipeServiceStep,
    "deploy_public_access": PublicAccessStep,
    "deploy_load_balancing": LoadBalancingStep,
    "deploy_recipe_job": RecipeJobStep,
    "wait_recipe_job_completion": RecipeJobWaitForCompletionStep,
    "decommission_public_access": PublicAccessDecommissionStep,
    "decommission_recipe_service": RecipeServiceDecommissionStep,
    "decommission_object_storage": OutputStorageDecommissionStep,
    "decommission_addons": AddonDecommissionStep,
    "decommission_node_resources": NodePoolDecommissionStep,
    "decommission_load_balancing": LoadBalancingDecommissionStep,
}

inferencing_commission_steps = [
    "provision_node_resources",
    "provision_output_storage",
    "deploy_addons",
    "deploy_recipe_service",
    "deploy_public_access",
    "deploy_load_balancing",
]

inferencing_decommission_steps = [
    "decommission_load_balancing",
    "decommission_public_access",
    "decommission_recipe_service",
    "decommission_object_storage",
    "decommission_node_resources",
    "decommission_addons",
]

fine_tuning_commission_steps = [
    "provision_node_resources",
    "provision_output_storage",
    "deploy_addons",
    "deploy_recipe_job",
    "wait_recipe_job_completion",
    "decommission_object_storage",
    "decommission_node_resources",
    "decommission_addons",
]

fine_tuning_decommission_steps = [
    "decommission_recipe_job",
    "decommission_object_storage",
    "decommission_node_resources",
    "decommission_addons",
]


import hashlib

class ControlPlaneManager(object):

    @classmethod
    def accept_recipe_directive(cls, recipe, uuid=None, directive='commission'):

        # if uuid is not passed, assign uuid the md5 hash value of recipe content

        if uuid is None:
            uuid = cls.get_recipe_md5_hash(recipe)

        # if recipe uuid matches, update the existing journal directive and return to 'active' state to resume.
        # if recipe uuid is not found, create a new journal
        # FIXME change this query to pull 'failed' state as well as active

        results = Journal.objects.filter(uuid=uuid)
        if results.count() == 0:
            command = cls.create_new_command(directive=directive, recipe=recipe, uuid=uuid)
        else:
            command = results.first().get_cmd()
            command = cls.update_recipe_directive(command=command, directive=directive)

        return command


    @classmethod
    def create_new_command(cls, directive, recipe, uuid):

        recipe_list = JsonUtil.loads(recipe)

        if isinstance(recipe_list, list) is False:
            recipe_list = [recipe_list]

        for recipe in recipe_list:
            recipe_type = recipe.get('type')

            if recipe_type == 'finetuning':
                return cls.create_new_fine_tuning_command(directive, recipe, uuid)

            elif recipe_type == 'inferencing':
                return cls.create_new_inference_command(directive, recipe, uuid)

            else:
                raise RuntimeError(f'recipe type not found / {recipe}')


    @classmethod
    def create_new_inference_command(cls, directive, recipe, uuid):

        command = Cmd(kind='inference')
        command.add_data('recipe', recipe)
        command.add_data('uuid', uuid)
        command.add_data('recipe_directive', directive)
        command.add_data('commission_steps', inferencing_commission_steps)
        command.add_data('decommission_steps', inferencing_decommission_steps)
        command.add_data('compartment_id', settings.COMPARTMENT_ID)
        command.add_data('oke_cluster_id', settings.OKE_CLUSTER_ID)
        command.add_data('region_name', settings.REGION_NAME)

        Journal.create_entry(cmd=command, uuid=uuid)
        return command

    @classmethod
    def create_new_fine_tuning_command(cls, directive, recipe, uuid):

        command = Cmd(kind='fine_tuning')
        command.add_data('recipe', recipe)
        command.add_data('uuid', uuid)
        command.add_data('recipe_directive', directive)
        command.add_data('commission_steps', fine_tuning_commission_steps)
        command.add_data('decommission_steps', fine_tuning_commission_steps)
        command.add_data('compartment_id', settings.COMPARTMENT_ID)
        command.add_data('oke_cluster_id', settings.OKE_CLUSTER_ID)
        command.add_data('region_name', settings.REGION_NAME)

        Journal.create_entry(cmd=command, uuid=uuid)
        return command

    @classmethod
    def is_directive_commission(cls, directive):
        return directive == 'commission'

    @classmethod
    def get_directive_steps(cls, command: Cmd):
        directive = command.get_data('recipe_directive', required=True)

        if cls.is_directive_commission(directive):
            return command.get_data('commission_steps')

        return command.get_data('decommission_steps')


    @classmethod
    def update_recipe_directive(cls, command, directive):
        """
        Set the directive AND set state to active.
        This can be used to resume from state = 'error'
        """

        try:
            cls.acquire_lease(command)
            command.add_data('recipe_directive', directive)
            Journal.update_cmd_active(cmd=command)
            return command

        finally:
            cls.discard_lease(command)


    @classmethod
    def get_recipe_md5_hash(cls, recipe):
        return hashlib.md5(recipe.encode('utf-8')).hexdigest()


    @classmethod
    def process_active_journals(cls):
        """
        This is the background processing entry point.
        Selects all journals that are in 'active' state.
        For each journal, process.
        """

        # FIXME Journal model has different enumeration of states -- fix me

        entries = Journal.get_active_entries()
        for entry in entries:
            command = entry.get_cmd()

            try:
                cls.process_active_journal(command=command)
                Journal.update_cmd_completed(cmd=command)

            except Exception as e:
                logger.exception(e)
                command.log_error(e)
                Journal.update_cmd_failed(command)

    @classmethod
    def process_active_journal(cls, command: Cmd):
        """
        Acquire the journal.
        An error is returned to caller if lease acquisition fails.
        """

        try:
            cls.acquire_lease(command)
            cls.process_acquired_journal(command)

        # any exit from this routine should
        # assure that leases are discarded

        finally:
            cls.discard_lease(command)

    @classmethod
    def process_acquired_journal(cls, command: Cmd):
        """
        We have the journal lease and the Journal will be in active mode.
        Proceed down the steps list for directive.
        Every step (handler) has the change to evaluate current state.
        If a step returns True, it has completed its job, otherwise False means
        it needs time to finish.  Check again later!
        """

        # TODO: we should only be processing ACTIVE journals here ... be sure that is the case.
        # TODO: confirm that if Directive changes we reset the Journal state to ACTIVE.

        try:
            steps = cls.get_directive_steps(command=command)
            for step_name in steps:
                command.add_log(f' CP / step / {step_name}')
                handler = handlers.get(step_name)

                if handler is None:
                    raise ControlPlaneError(f'CP / step / {step_name} / not found')

                # the handler contract:
                # return True if the step is completed and the control plane is free to move forward.from
                # Otherwise a handler returning False means the step is still pending, in which case
                # the CP suspends any further processing of this journal in this thread.

                is_step_completed = handler.handle_step(cmd=command)
                if is_step_completed is False:
                    return

                # the journal contains the entire record for any given recipe.  It must be persisted
                # after each handler call to be sure updates are durably persisted.

                Journal.update_entry(command)
                cls.reacquire_lease(command)

            # IFF all step handlers reported True, the command should be marked as completed

            command.log_success('CP / command completed')
            Journal.update_cmd_completed(command)


        # any exit from this routine should assure the
        # command changes have been persisted to the database.

        finally:
            Journal.update_entry(command)


    @classmethod
    def acquire_lease(cls, command: Cmd):
        """
        only one process can actively process a journal at a time.
        A lease is a journal table column with a random UUID generated by the worker thread.
        An expiration date is returned.

        If acquired:
            the worker thread can proceed with a pass at processing the command steps.
            the worker thread updates the journal in DB with new data, logs etc.
            the journal update has a side effect of renewing the lease.

        Timeouts:
            if an API or other time-out occurs, the worker records
            the state and relinquishes the journal (discards the lease).
            That allows another process thread to acquire and try again at a later point in time.

        Errors:
            if an error is encountered, the worker records state as 'error' and relinquishes the journal (discards the lease).
            The user must examine the problem, fix it and then clear the deployment state back to 'active'.
            In that case, the journal will be eligible to resume where it left off.

        After completing a pass:
            the worker thread should explicitly discard the journal.

        Abandoned leases:
            If a worker thread fails to release a journal, another thread can acquire the journal after the expiration
            time period has elapsed.
        """

        # TODO implement me (only required if we run more than one kubernetes pod replica)
        pass

    @classmethod
    def reacquire_lease(cls, command: Cmd):
        """
        called when we already have the lease (or at least had it at one point.
        simply confirms this thread is the owner and extends the expiration time out.
        """

        # TODO implement me (only required if we run more than one kubernetes pod replica)
        pass

    @classmethod
    def discard_lease(cls, command: Cmd):
        """
        """

        # TODO implement me
        pass

    @classmethod
    def reclaim_lease_orphans(cls):
        """
        Selects all journals that are in LEASED state but with an expired lease.
        This should rarely (hopefully never) take place
        """
        # TODO implement me (only required if we run more than one kubernetes pod replica)
        pass
