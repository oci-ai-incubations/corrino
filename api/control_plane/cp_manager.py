from api.control_plane.handlers.addon_handlers import AddonStep, AddonDecomStep
from api.control_plane.handlers.ingress_handlers import PublicAccessStep, PublicAccessDecomStep
from api.control_plane.handlers.load_balancing_handlers import LoadBalancingStep, LoadBalancingDecomStep
from api.control_plane.handlers.node_handlers import NodeStep, NodeDecomStep
from api.control_plane.handlers.recipe_handlers import RecipeStep, RecipeDecomStep, RecipeJobStep, \
    RecipeJobWaitForCompletionStep
from api.control_plane.handlers.storage_handlers import OutputStorageStep, OutputStorageDecomStep
from journal.models import Journal
from utils import Cmd, CmdUtil

import logging

from utils.utils_json import JsonUtil

logger = logging.getLogger("app")

handlers = {
    "provision_node_resources": NodeStep,
    "provision_output_storage": OutputStorageStep,
    "deploy_addons": AddonStep,
    "deploy_recipe_service": RecipeStep,
    "deploy_public_access": PublicAccessStep,
    "deploy_load_balancing": LoadBalancingStep,
    "deploy_recipe_job": RecipeJobStep,
    "wait_recipe_job_completion": RecipeJobWaitForCompletionStep,
    "decommission_public_access": PublicAccessDecomStep,
    "decommission_recipe_service": RecipeDecomStep,
    "decommission_object_storage": OutputStorageDecomStep,
    "decommission_addons": AddonDecomStep,
    "decommission_node_resources": NodeDecomStep,
    "decommission_load_balancing": LoadBalancingDecomStep,
}

inferencing_commission_steps = [
    {"name": "provision_node_resources"},
    {"name": "provision_output_storage"},
    {"name": "deploy_addons"},
    {"name": "deploy_recipe_service"},
    {"name": "deploy_public_access"},
    {"name": "deploy_load_balancing"},
]

inferencing_decommission_steps = [
    {"name": "decommission_load_balancing"},
    {"name": "decommission_public_access"},
    {"name": "decommission_recipe_service"},
    {"name": "decommission_object_storage"},
    {"name": "decommission_node_resources"},
    {"name": "decommission_addons"},
]

fine_tuning_commission_steps = [
    {"name": "provision_node_resources"},
    {"name": "provision_output_storage"},
    {"name": "deploy_addons"},
    {"name": "deploy_recipe_job"},
    {"name": "wait_recipe_job_completion"},
    {"name": "decommission_object_storage"},
    {"name": "decommission_node_resources"},
    {"name": "decommission_addons"},
]

fine_tuning_decommission_steps = [
    {"name": "decommission_recipe_job"},
    {"name": "decommission_object_storage"},
    {"name": "decommission_node_resources"},
    {"name": "decommission_addons"},
]


import hashlib

class ControlPlaneManager(object):

    @classmethod
    def handle_request(cls, recipe, uuid=None, directive='commission'):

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
            recipe_desc = recipe.get('recipe')
            recipe_type = recipe_desc.get('type')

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

        Journal.create_entry(cmd=command, uuid=uuid)
        return command

    @classmethod
    def is_commission(cls, directive):
        return directive == 'commission'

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
            directive = command.get_data('recipe_directive', required=True)

            try:
                cls.process_active_journal(directive=directive, command=command)
                Journal.update_cmd_completed(cmd=command)

            except Exception as e:
                logger.exception(e)
                command.log_error(e)
                Journal.update_cmd_failed(command)

    @classmethod
    def process_active_journal(cls, directive, command: Cmd):
        """
        Acquire the journal.
        An error is returned to caller if lease acquisition fails.
        """

        try:
            cls.acquire_lease(command)
            cls.process_acquired_journal(directive, command)

        finally:
            cls.discard_lease(command)

    @classmethod
    def process_acquired_journal(cls, directive, command: Cmd):
        """
        journal state (one of):
            active
            error
            done

        We have the journal lease and the Journal will be in active mode.
        Directive could have changed.
        Proceed down the steps list for directive.
        Every step (handler) has the change to evaluate current state.
        """

        if cls.is_commission(directive):
            steps = command.get_data('commission_steps')
        else:
            steps = command.get_data('decommission_steps')

        for step in steps:
            name = step.get('name')
            command.add_log(f'{name}')
            handler = handlers.get(name)

            if handler is None:
                raise RuntimeError(f'{name} / not found')

            handler.handle_step(cmd=command)
            cls.reacquire_lease(command)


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
