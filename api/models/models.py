import logging
from django.db import models
from django.utils import timezone

from api.control_plane.digest import Digest
from utils import CmdUtil
from utils.utils_json_encoder import CustomJSONEncoder
from .lookups import Precision, CheckpointFormat, GPUArch, LLMFamily

logger = logging.getLogger("corrino")

class Deployment(models.Model):
    """
    Deployments support time-line process tracking
    """

    class States(models.TextChoices):
        ACTIVE = 'active'
        FAILED = 'failed'
        COMPLETED = 'completed'
        SCHEDULED = 'scheduled'
        SUSPENDED = 'suspended'
        CANCELED = 'canceled'
        ARCHIVED = 'archived'

        # corrino specific states
        DEPLOYING = 'deploying'
        UNDEPLOYING = 'undeploying'
        MONITORING = 'monitoring'

    created_at = models.DateTimeField(default=timezone.now)
    state = models.CharField(max_length=250, null=True, choices=States.choices, default=States.ACTIVE)
    uuid =  models.CharField(max_length=250, null=False, unique=True)
    command = models.JSONField(null=True, encoder=CustomJSONEncoder)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return 'Deployment {} / {} / {} ...'.format(self.id, self.state, self.command)

    def get_id(self):
        return self.id

    def get_cmd(self):
        return Digest(self.command)

    def is_state_active(self):
        return self.state in [Deployment.States.ACTIVE]

    def is_ready_for_dependents(self):
        """
        Returns True if this deployment is in a state that satisfies dependencies.
        A deployment is considered ready when it's monitoring (running) or completed.
        """
        return self.state in [Deployment.States.MONITORING, Deployment.States.COMPLETED]
    
    def is_transitioning_to_ready(self):
        """
        Returns True if this deployment just transitioned to a state that makes it ready for dependents.
        Used to trigger dependency activation checks.
        """
        return self.state == Deployment.States.MONITORING

    @staticmethod
    def get_ready_states_for_dependents():
        """
        Returns the list of states that indicate a deployment is ready to satisfy dependencies.
        """
        return [Deployment.States.MONITORING, Deployment.States.COMPLETED]

    @staticmethod
    def should_trigger_dependency_activation(state):
        """
        Returns True if transitioning to this state should trigger dependency activation checks.
        Only MONITORING state should trigger this, as it indicates the deployment is now ready.
        """
        return state == Deployment.States.MONITORING

    @staticmethod
    def create_entry(cmd : Digest, uuid, state=States.ACTIVE):

        entry = Deployment()
        entry.state = state
        entry.uuid = uuid

        # Database ORM port / PostgreSQL: entry command has to be a stringified JSON string
        # entry.command = CmdUtil.to_json(cmd)

        # Database ORM port / Oracle ADB: entry command has to be a dictionary (or perhaps list)
        entry.command = cmd.get_dict()

        entry.save()

        # second save on creation writes the entry primary key into the command JSON itself.

        cmd.set_key(entry.id)
        entry.command = cmd.get_dict()
        entry.save()

        # logger.debug('journal entry {} created: {}'.format(entry.id, cmd))
        return entry.id

    @staticmethod
    def get_entry (entry_id):
        try:
            entry = Deployment.objects.get(pk=entry_id)
            return entry
        except Deployment.DoesNotExist:
            logging.error('Queue.DoesNotExist unable to find entry {}'.format(entry_id))

    @staticmethod
    def delete_entry (entry_id):
        try:
            entry = Deployment.objects.get(pk=entry_id)
            entry.delete()
            return entry
        except Deployment.DoesNotExist:
            logging.error('Queue.DoesNotExist unable to find entry {}'.format(entry_id))

    @staticmethod
    def is_entry_state_active(entry_id):
        entry = Deployment.objects.get(pk=entry_id)
        return entry.state in [Deployment.States.ACTIVE]

    @staticmethod
    def get_entry_state_state(entry_id):
        entry = Deployment.objects.get(pk=entry_id)
        return entry.state

    @staticmethod
    def get_all_entries ():
        result = Deployment.objects.all()
        return result

    @staticmethod
    def get_all_current_entries ():
        result = Deployment.objects.filter(state__in=[Deployment.States.ACTIVE,
                                                      Deployment.States.DEPLOYING,
                                                      Deployment.States.MONITORING,
                                                      Deployment.States.UNDEPLOYING,
                                                      Deployment.States.COMPLETED,
                                                      Deployment.States.FAILED,
                                                      Deployment.States.SCHEDULED])
        return result

    @staticmethod
    def get_eligible_entries ():
        result = Deployment.objects.filter(state__in=[Deployment.States.ACTIVE,
                                                      Deployment.States.DEPLOYING,
                                                      Deployment.States.MONITORING,
                                                      Deployment.States.UNDEPLOYING,
                                                      Deployment.States.SCHEDULED])
        return result

    @staticmethod
    def get_active_entries ():
        result = Deployment.objects.filter(state=Deployment.States.ACTIVE)
        return result

    @staticmethod
    def get_deploying_entries ():
        result = Deployment.objects.filter(state=Deployment.States.DEPLOYING)
        return result

    @staticmethod
    def get_undeploying_entries ():
        result = Deployment.objects.filter(state=Deployment.States.UNDEPLOYING)
        return result

    @staticmethod
    def get_monitoring_entries ():
        result = Deployment.objects.filter(state=Deployment.States.MONITORING)
        return result

    @staticmethod
    def get_scheduled_entries ():
        result = Deployment.objects.filter(state=Deployment.States.SCHEDULED)
        return result

    @staticmethod
    def get_failed_entries ():
        result = Deployment.objects.filter(state=Deployment.States.FAILED)
        return result

    @staticmethod
    def get_suspended_entries ():
        result = Deployment.objects.filter(state=Deployment.States.SUSPENDED)
        return result

    @staticmethod
    def get_archived_entries ():
        result = Deployment.objects.filter(state=Deployment.States.ARCHIVED)
        return result

    @staticmethod
    def get_completed_entries ():
        result = Deployment.objects.filter(state=Deployment.States.COMPLETED)
        return result
    
    @staticmethod
    def get_entry_by_uuid(uuid):
        try:
            result = Deployment.objects.filter(uuid=uuid)
            if not result:
                logging.error('Deployment entry does not exist - unable to find entry with uuid {}'.format(uuid))
                return None
            return result[0]
        except Deployment.DoesNotExist:
            logging.error('Deployment entry does not exist - unable to find entry with uuid {}'.format(uuid))
            return None

    @staticmethod
    def update_entry(cmd : Digest):
        entry = Deployment.objects.get(pk=cmd.get_key())
        entry.command = cmd.get_dict()
        entry.save()
        return entry

    @staticmethod
    def update_cmd_state(cmd : Digest, state):
        entry = Deployment.objects.get(pk=cmd.get_key())
        entry.command = cmd.get_dict()
        entry.state = state
        entry.save()
        return entry

    @staticmethod
    def update_cmd_active(cmd: Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.ACTIVE)

    @staticmethod
    def update_cmd_deploying(cmd: Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.DEPLOYING)

    @staticmethod
    def update_cmd_undeploying(cmd: Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.UNDEPLOYING)

    @staticmethod
    def update_cmd_monitoring(cmd: Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.MONITORING)

    @staticmethod
    def update_cmd_completed(cmd : Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.COMPLETED)

    @staticmethod
    def update_cmd_scheduled(cmd : Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.SCHEDULED)

    @staticmethod
    def update_cmd_suspended(cmd : Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.SUSPENDED)

    @staticmethod
    def update_cmd_failed(cmd : Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.FAILED)

    @staticmethod
    def update_cmd_archived(cmd : Digest):
        return Deployment.update_cmd_state(cmd, Deployment.States.ARCHIVED)



class Manifest(models.Model):
    """
    Kubernetes Manifest File Archive
    """

    created_at = models.DateTimeField(default=timezone.now)
    uuid =  models.CharField(max_length=250, null=False, unique=False)
    yaml = models.TextField(null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return 'Manifest {} / {}'.format(self.id, self.uuid)
    


class LLMModel(models.Model):
    name             = models.CharField(max_length=128, unique=True)
    family           = models.ForeignKey(LLMFamily, on_delete=models.PROTECT)
    num_param_in_billions         = models.FloatField(help_text="Billions of parameters")
    num_hidden_layers      = models.IntegerField()
    num_attention_heads     = models.IntegerField()
    num_key_value_heads     = models.IntegerField()
    intermediate_size       = models.IntegerField()
    #hidden_size      = models.IntegerField()
    head_dim      = models.IntegerField()
    #max_position_embeddings      = models.IntegerField()
    #torch_dtype      = models.CharField(max_length=250, null=False)
    #checkpoint_format      = models.CharField(max_length=250, null=False)
    #checkpoint_formats = models.ManyToManyField(CheckpointFormat)
    precision = models.ForeignKey(Precision, on_delete=models.PROTECT)

    def __str__(self):
        return f"{self.name} ({self.num_param_in_billions}B)"

class InferenceEngine(models.Model):
    name                   = models.CharField(max_length=64, unique=True)       # vLLM, TGI, TRT-LLM
    version                = models.CharField(max_length=32)
    supported_families     = models.ManyToManyField(LLMFamily)                  # Llama, Mistral, etc.
    supported_precisions   = models.ManyToManyField(Precision)
    supported_chk_formats  = models.ManyToManyField(CheckpointFormat)
    supported_gpu_arches   = models.ManyToManyField(GPUArch)                    # SM80, SM90 …
    tp_support             = models.BooleanField(default=True)
    pp_support             = models.BooleanField(default=True)
    multinode_tp_support   = models.BooleanField(default=False)
    needs_nvlink_for_tp    = models.BooleanField(default=False)
    needs_rdma_for_xnode   = models.BooleanField(default=False)
    container_image        = models.CharField(max_length=256)
    docs_url               = models.URLField()

    def __str__(self):
        return f"{self.name} v{self.version}"

class GPUShape(models.Model):
    """
    One row per OCI compute shape.
    """
    name            = models.CharField(max_length=64, unique=True)            # BM.GPU.H100.8
    gpu_arch        = models.ForeignKey(GPUArch, on_delete=models.PROTECT)
    vram_gb         = models.IntegerField()
    gpus_per_node   = models.IntegerField()
    nvlink          = models.BooleanField()
    rdma            = models.BooleanField()
    region          = models.CharField(max_length=32)
    local_nvme_gb   = models.IntegerField()

    def __str__(self):
        return f"{self.name} ({self.vram_gb}GB x{self.gpus_per_node})"


