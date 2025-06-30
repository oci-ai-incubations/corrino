from api.control_plane.digest import Digest
from api.exceptions import *
from api.handlers import *
from api.sdk.k8s_client import restart_k8s_client
from api.sdk.oci_client import restart_oci_client
from api.models import Deployment
from django.conf import settings
import logging
import threading
import time
import hashlib
import os
import signal


logger = logging.getLogger("control")

# Name for kubernetes object should match kubernetes "Kind".
# Not all things in list are kubernetes "Kind".
handlers = {
    "deploy_node_resources": NodePoolHandler,
    "deploy_addons": AddonHandler,
    "deploy_recipe_deployment": RecipeDeploymentCommissionHandler,
    "deploy_recipe_job": RecipeJobDeployHandler,
    "deploy_storage_job": StorageCollectionJobHandler,
    "deploy_recipe_storage": RecipeStorageCommissionHandler,
    "deploy_recipe_service": RecipeServiceCommissionHandler,
    "deploy_public_access": PublicAccessCommissionHandler,
    "deploy_load_balancing": LoadBalancingHandler,
    "deploy_node_autoscaling": NodePoolAutoScalingCommissionHandler,
    "deploy_pod_autoscaling": PodAutoScalingCommissionHandler,
    "deploy_data_collection": DataCollectionCommissionHandler,
    "deploy_leader_worker_set": RecipeLWSCommissionHandler,
    "deploy_node_labeler": NodePoolLabelerCommissionHandler,
    "deploy_mig_config": MigConfigCommissionHandler,
    "deploy_local_queue": LocalQueueCommissionHandler,
    "deploy_cohort": CohortCommissionHandler,
    "deploy_namespace": NamespaceCommissionHandler,
    "deploy_priority_class": PriorityClassCommissionHandler,
    "deploy_cluster_queue": ClusterQueueCommissionHandler,
    "deploy_resource_flavors": ResourceFlavorCommissionHandler,
    "deploy_prometheus": PrometheusCommissionHandler,
    "monitor_recipe_service": RecipeDeploymentMonitoringHandler,
    "monitor_recipe_job": RecipeJobMonitoringHandler,
    "monitor_storage_job": StorageCollectionMonitoringHandler,
    "monitor_team": TeamMonitoringHandler,
    "decommission_public_access": PublicAccessDecommissionHandler,
    "decommission_recipe_deployment": RecipeDeploymentDecommissionHandler,
    "decommission_recipe_job": RecipeJobDecommissionHandler,
    "decommission_storage_job": StorageCollectionJobDecommissionHandler,
    "decommission_recipe_storage": RecipeStorageDecommissionHandler,
    "decommission_recipe_service": RecipeServiceDecommissionHandler,
    "decommission_addons": AddonDecommissionHandler,
    "decommission_node_resources": NodePoolDecommissionHandler,
    "decommission_load_balancing": LoadBalancingDecommissionHandler,
    "deploy_shared_pool_resources": SharedNodePoolHandler,
    "deploy_cluster_network_resources": ClusterNetworkCommissionHandler,
    "monitor_shared_pool_resources": SharedNodePoolMonitoringHandler,
    "monitor_cluster_network_resources": ClusterNetworkMonitoringHandler,
    "decommission_shared_pool_resources": SharedNodePoolDecommissionHandler,
    "decommission_cluster_network_resources": ClusterNetworkDecommissionHandler,
    "decommission_node_autoscaling": NodePoolAutoScalingDecommissionHandler,
    "decommission_pod_autoscaling": PodAutoScalingDecommissionHandler,
    "decommission_prometheus": PrometheusDecommissionHandler,
    "decommission_data_collection": DataCollectionDecommissionHandler,
    "decommission_leader_worker_set": RecipeLWSDecommissionHandler,
    "decommission_update": UpdateDecommissionHandler,
    "decommission_cohort": CohortDecommissionHandler,
    "decommission_namespace": NamespaceDecommissionHandler,
    "decommission_cluster_queue": ClusterQueueDecommissionHandler,
    "decommission_local_queue": LocalQueueDecommissionHandler,
    "decommission_resource_flavors": ResourceFlavorDecommissionHandler,
    "decommission_priority_class": PriorityClassDecommissionHandler,
}

service_commission_steps = [
    {"name": "deploy_node_resources", "state": "-"},
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_node_autoscaling", "state": "-"},
    {"name": "deploy_addons", "state": "-"},
    {"name": "deploy_recipe_storage", "state": "-"},
    {"name": "deploy_recipe_deployment", "state": "-"},
    {"name": "deploy_recipe_service", "state": "-"},
    {"name": "deploy_leader_worker_set", "state": "-"},
    {"name": "deploy_prometheus", "state": "-"},
    {"name": "deploy_pod_autoscaling", "state": "-"},
    {"name": "deploy_public_access", "state": "-"},
    {"name": "deploy_data_collection", "state": "-"},
    {"name": "monitor_recipe_service", "state": "-"},
]

service_decommission_steps = [
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_public_access", "state": "-"},
    {"name": "decommission_leader_worker_set", "state": "-"},
    {"name": "decommission_recipe_service", "state": "-"},
    {"name": "decommission_recipe_deployment", "state": "-"},
    {"name": "decommission_addons", "state": "-"},
    {"name": "decommission_pod_autoscaling", "state": "-"},
    {"name": "decommission_prometheus", "state": "-"},
    {"name": "decommission_node_autoscaling", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

job_commission_steps = [
    {"name": "deploy_node_resources", "state": "-"},
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_addons", "state": "-"},
    {"name": "deploy_recipe_storage", "state": "-"},
    {"name": "deploy_prometheus", "state": "-"},
    {"name": "deploy_recipe_job", "state": "-"},
    {"name": "monitor_recipe_job", "state": "-"},
    {"name": "deploy_storage_job", "state": "-"},
    {"name": "deploy_data_collection", "state": "-"},
    {"name": "monitor_storage_job", "state": "-"},
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_recipe_job", "state": "-"},
    {"name": "decommission_storage_job", "state": "-"},
    {"name": "decommission_recipe_storage", "state": "-"},
    {"name": "decommission_prometheus", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

job_decommission_steps = [
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_recipe_job", "state":"-"},
    {"name": "decommission_storage_job", "state": "-"},
    {"name": "decommission_prometheus", "state": "-"},
    {"name": "decommission_addons", "state": "-"},
    {"name": "decommission_node_resources", "state": "-"},
]

# More can be added here as things are required / wanted.
update_commission_steps = [
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_mig_config", "state": "-"},
    {"name": "decommission_update", "state": "-"},
]

shared_pool_commission_steps = [
    {"name": "deploy_shared_pool_resources", "state": "-"},
    {"name": "deploy_cluster_network_resources", "state": "-"},
    {"name": "deploy_node_labeler", "state": "-"},
    {"name": "deploy_mig_config", "state": "-"},
    {"name": "deploy_node_autoscaling", "state": "-"},
    {"name": "deploy_data_collection", "state": "-"},
    {"name": "monitor_shared_pool_resources", "state": "-"},
    {"name": "monitor_cluster_network_resources", "state": "-"},
]

shared_pool_decommission_steps = [
    {"name": "decommission_data_collection", "state": "-"},
    {"name": "decommission_node_autoscaling", "state": "-"},
    {"name": "decommission_cluster_network_resources", "state": "-"},
    {"name": "decommission_shared_pool_resources", "state": "-"},
]

team_commission_steps = [
    {"name": "deploy_namespace", "state": "-"},
    {"name": "deploy_cohort", "state": "-"},
    {"name": "deploy_resource_flavors", "state": "-"},
    {"name": "deploy_cluster_queue", "state": "-"},
    {"name": "deploy_local_queue", "state": "-"},
    {"name": "deploy_priority_class", "state": "-"},
    {"name": "monitor_team", "state": "-"},
]

team_decommission_steps = [
    {"name": "decommission_local_queue", "state": "-"},
    {"name": "decommission_cluster_queue", "state": "-"},
    {"name": "decommission_resource_flavors", "state": "-"},
    {"name": "decommission_priority_class", "state": "-"},
    {"name": "decommission_cohort", "state": "-"},
    {"name": "decommission_namespace", "state": "-"},
    
]



version = 'corrino-1.0.1'

# Mode to steps mapping
mode_steps_map = {
    'job': {
        'commission': job_commission_steps,
        'decommission': job_decommission_steps
    },
    'service': {
        'commission': service_commission_steps,
        'decommission': service_decommission_steps
    },
    'update': {
        'commission': update_commission_steps,
        'decommission': []  # No decommission steps for update mode
    },
    'shared_node_pool': {
        'commission': shared_pool_commission_steps,
        'decommission': shared_pool_decommission_steps
    },
    'team': {
        'commission': team_commission_steps,
        'decommission': team_decommission_steps
    }
}

class ControlPlaneManager(object):
    """
    This is the controller construct for the system.  It manages Digest state and delegates
    use-case specific, stepwise processing to Handler implementations.
    """

    @classmethod
    def create_deployment(cls, recipe):
        # already has computed values here from API
        uuid = cls.get_recipe_md5_hash(recipe[Digest.recipe_key_deployment_name])
        command = cls.create_new_command(directive='commission', recipe=recipe, uuid=uuid)
        return command

    @classmethod
    def archive_deployment(cls, uuid):

        results = Deployment.objects.get(uuid=uuid)
        Deployment.update_cmd_archived(cmd=results.get_cmd())


    @classmethod
    def get_digest(cls, uuid) -> Digest:

        deployment = Deployment.objects.get(uuid=uuid)
        return Digest(deployment.command)


    @classmethod
    def commission_deployment(cls, uuid):

        results = Deployment.objects.get(uuid=uuid)
        command = cls.update_directive(command=results.get_cmd(), directive='commission')
        return command


    @classmethod
    def decommission_deployment(cls, uuid):

        results = Deployment.objects.get(uuid=uuid)
        command = cls.update_directive(command=results.get_cmd(), directive='decommission')
        return command


    @classmethod
    def create_new_command(cls, directive, recipe, uuid):

        # create a new command and initialize it with the public (aka contract)
        # form of the recipe.  this acceptable step adds several internal key/value
        # pairs to the recipe to facilitate downstream processing.

        # RecipeValidator(recipe).validate(throw_exception=True)

        command = Digest(kind=version)
        command.accept_contract_recipe(recipe)

        command.add_data('uuid', uuid)
        command.set_directive(directive)

        compartment_id = command.get_recipe_compartment_id()

        command.add_data('compartment_id', compartment_id)
        command.add_data('oke_cluster_id', settings.OKE_CLUSTER_ID)
        command.add_data('region_name', settings.REGION_NAME)

        command.add_log(f'Command / initializing')
        command.add_log(f'Canonical / name assignment / {command.get_canonical_name()}')

        # Get the recipe mode
        mode = command.get_recipe_mode()
        directive = 'commission' if command.is_directive_commission() else 'decommission'
        
        try:
            steps = mode_steps_map[mode][directive]
            command.set_steps(steps)
        except KeyError:
            raise RecipeError(f'unexpected recipe mode or missing steps for mode: {mode}')

        Deployment.create_entry(cmd=command, uuid=uuid)
        return command

    @classmethod
    def is_directive_commission(cls, directive):
        return directive == 'commission'


    @classmethod
    def update_directive(cls, command: Digest, directive):

        try:
            ControlPlaneLeaseManager.acquire_lease(command)
            # set the directive and cancel active or pending
            # steps that have not yet been processed

            command.set_directive(directive)
            command.cancel_active_or_pending_steps()

            # append the new directive steps at the end
            # set command to active to start processing

            # Get the recipe mode
            mode = command.get_recipe_mode()
            directive = 'commission' if command.is_directive_commission() else 'decommission'
            
            try:
                steps = mode_steps_map[mode][directive]
                command.add_steps(steps)
            except KeyError:
                raise RecipeError(f'unexpected recipe mode or missing steps for mode: {mode}')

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
    def process_eligible_deployments(cls):
        """
        This is the background processing entry point.
        Selects all deployments that are in 'active' state.
        For each deployment, process.
        """

        entries = Deployment.get_eligible_entries()
        for entry in entries:
            command = entry.get_cmd()

            try:
                cls.process_eligible_deployment(command=command)

            except OCIConnectionTimeoutEphemeralError as synopsis:
                cls.process_oci_client_timeout(synopsis)

            except ControlPlaneEphemeralError as synopsis:
                cls.process_ephemeral_exception(synopsis)

            except ControlPlaneError as error:
                logger.warning(error)
                command.log_error(error)
                Deployment.update_cmd_failed(command)

            except Exception as e:
                logger.exception(e)
                command.log_error(e)
                Deployment.update_cmd_failed(command)

    @classmethod
    def process_eligible_deployment(cls, command: Digest):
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
    def process_acquired_deployment(cls, command: Digest):
        """
        We have the deployment lease and the Deployment will be in active mode.
        Proceed down the steps list for directive.
        Every step (handler) has the change to evaluate current state.
        If a step returns True, it has completed its job, otherwise False means
        it needs time to finish.  Check again later!
        """

        try:
            command.assert_version_support(version)
            directive = command.get_directive()
            steps = command.get_steps()

            for step in steps:

                if command.is_step_done(step) or command.is_step_canceled(step):
                    continue

                step_name = step.get('name')
                logger.info(f'Step / {step_name} / {command.get_canonical_name()} / {command.get_uuid()} ')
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

                # Deployment.update_entry(command)
                nominal_deployment_state = handler.get_nominal_deployment_state(cmd=command)
                # command.set_step_deployment_state_change(step, nominal_deployment_state)
                Deployment.update_cmd_state(command, state=nominal_deployment_state)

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


    @classmethod
    def process_oci_client_timeout(cls, synopsis):
        """
        This is called when the sentinel encounters a timeout exception.  We respond by
        re-initializing SDK and API clients as a defensive / resiliency measure.
        The main point is that we do not want ephemeral errors to appear in the deployment digest logs.
        """

        logger.warning(synopsis)
        restart_k8s_client()
        restart_oci_client()


    @classmethod
    def process_ephemeral_exception(cls, synopsis):
        """
        This is a generic ephemeral message according to the sentinel.  Simply log a warning.
        The normal periodic cycles should allow this to clear up.
        The main point is that we do not want ephemeral errors to appear in the deployment digest logs.
        """

        logger.warning(synopsis)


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
    def acquire_lease(cls, command: Digest):

        passes = 0
        max_attempts = 5
        wait_between_attempts_secs = 1
        uuid = command.get_data('uuid', required=True)

        while passes < max_attempts:

            passes += 1
            ident = threading.get_ident()
            current_holder = cls.local_leases.get(uuid)

            if current_holder is None:
                cls.local_leases[uuid] = ident
                return

            if current_holder == ident:
                return

            logger.warning(f'lease busy / waiting pass {passes} / {uuid}')
            time.sleep(wait_between_attempts_secs)

        raise LeaseBusyError(f'unable to acquire lease / {uuid} ')


    @classmethod
    def reacquire_lease(cls, command: Digest):
        """
        called when we already have the lease (or at least had it at one point.
        simply confirms this thread is the owner and extends the expiration time out.
        """

        cls.acquire_lease(command)


    @classmethod
    def discard_lease(cls, command: Digest):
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
    NOTE: there are two ways background processing can occur.  The primary means is through Django
    manage.py
    """

    monitor_thread = None
    processor_thread = None
    passes = 0
    passes_tracker = None

    @classmethod
    def initialize(cls):
        """
        Initialize background processing if enabled.
        """

        if settings.CP_BACKGROUND_PROCESSING_ENABLED:
            cls.start_threads()

    @classmethod
    def start_threads(cls):
        """
        Background processing runs only within a single daemon thread
        TODO: enhance and test lease logic to assure it is threadsafe
        """

        if cls.processor_thread:
            logger.warning('background processing / already initiated / ok')
            return cls.processor_thread

        logger.info('background processing / daemon threads initiated')

        cls.processor_thread = threading.Thread(target=cls.background_processor, daemon=True)
        cls.processor_thread.start()

        cls.monitor_thread = threading.Thread(target=cls.thread_monitor, daemon=True)
        cls.monitor_thread.start()

        return cls.processor_thread

    @classmethod
    def background_processor(cls):
        """
        Daemon thread method ... this should execute forever.
        """

        try:
            while True:
                cls.passes += 1
                time.sleep(int(settings.CP_BACKGROUND_INTERVAL_SECONDS))
                ControlPlaneManager.process_eligible_deployments()

                if cls.passes % 100 == 0:
                    logger.info(f'background_processor / passes / {cls.passes}')

                if cls.passes > settings.CP_BACKGROUND_TERMINATE_AFTER_N_PASSES:
                    logger.info(f'background_processor / passes / {cls.passes} / {os.getpid()}')
                    cls.terminate_process()

        except Exception as ex:
            logger.critical(f'background_processor / {str(ex)}')
            logger.exception(ex)
            cls.terminate_process()


    @classmethod
    def thread_monitor(cls):
        """
        """

        try:
            while True:
                time.sleep(int(settings.CP_THREAD_MONITOR_INTERVAL_SECONDS))

                # threads = threading.enumerate()
                # for thread in threads:
                #     logger.info(f'thread_monitor / {thread.name} / alive / {thread.is_alive()}')

                cls.background_health_check()

        except Exception as ex:
            logger.error(f'thread_monitor / {str(ex)}')
            logger.exception(ex)
            cls.terminate_process()


    @classmethod
    def background_health_check(cls):
        """
        If the thread_monitor sees that the passes number is not changing, exit immediately.
        rely on the Kubernetes scheduler logic to restart the pod for us.
        """

        if cls.passes == cls.passes_tracker:
            logger.critical(f'background_health_check / STALLED / processing halted after {cls.passes_tracker} passes')
            cls.terminate_process()

        logger.info(f'background_health_check / normal / passes / {cls.passes} / tracker / {cls.passes_tracker}')
        cls.passes_tracker = cls.passes


    @classmethod
    def terminate_process(cls):
        """
        This method is called when background processing has encountered a critical / unrecoverable
        condition or logic that triggers a mandatory restart of the process.
        Exit the process (not this thread)
        """
        logger.critical(f'terminate_process / terminating / {os.getpid()}')
        os.kill(os.getpid(), signal.SIGINT)



class ControlPlaneValidator(object):

    @classmethod
    def initialize(cls):
        logger.info(f'Corrino / version / {settings.CONTROL_PLANE_VERSION}')
        cls.validate()

    @classmethod
    def validate(cls):

        cls.validate_steps_list(service_commission_steps)
        cls.validate_steps_list(service_decommission_steps)
        cls.validate_steps_list(job_commission_steps)
        cls.validate_steps_list(job_decommission_steps)

    @classmethod
    def validate_steps_list(cls, steps_list):

        for step in steps_list:
            handler_name = Digest.get_step_name(step)
            if handlers.get(handler_name) is None:
                raise ControlPlaneError(f'handler implementation not found / {handler_name}')


ControlPlaneValidator.initialize()
ControlPlaneBackgroundProcessor.initialize()
