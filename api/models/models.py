import logging
from django.db import models
from django.utils import timezone

from api.control_plane.digest import Digest
from utils import CmdUtil
from utils.utils_json_encoder import CustomJSONEncoder

logger = logging.getLogger("corrino")


# =============================================================================
# Lookup Models
# =============================================================================
# Lookup models store predefined sets of values that other models reference
# via foreign keys. They act like controlled vocabularies or database-stored
# enums, ensuring data consistency and enabling easy management of reference
# data (e.g., GPU architectures, model families, precision types).

class Precision(models.Model):
    """
    bf16, fp16, fp8, int8, int4 … (weights dtype).
    """
    code = models.CharField(max_length=8, unique=True)
    bytes_per_parameter = models.IntegerField()

    def __str__(self):
        return self.code


class CheckpointFormat(models.Model):
    """
    safetensors, gguf, trt_plan, etc.
    """
    code = models.CharField(max_length=16, unique=True)

    def __str__(self):
        return self.code


class GPUArch(models.Model):
    """
    High-level GPU architecture - used to match engines & shapes.
    """
    code = models.CharField(max_length=16, unique=True)  # e.g. SM80, SM90, MI300X
    vendor = models.CharField(max_length=16)             # NVIDIA / AMD / Intel

    def __str__(self):
        return f"{self.code} ({self.vendor})"


class LLMFamily(models.Model):
    """
    Broad architectural family (llama, mistral, falcon …)
    """
    name = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return self.name


class InterconnectType(models.Model):
    """
    GPU interconnect types (none, pcie, nvlink, infinity_fabric)
    """
    code = models.CharField(max_length=16, unique=True)
    bandwidth_gbps = models.IntegerField(null=True, blank=True, help_text="Bandwidth in Gbps")
    
    def __str__(self):
        return self.code


class DeploymentStrategy(models.Model):
    """
    Available deployment strategies for LLM inference
    """
    code = models.CharField(max_length=32, unique=True)
    description = models.TextField(blank=True)
    
    def __str__(self):
        return self.code


# =============================================================================
# Main Models
# =============================================================================
# Main models contain the core business data and domain logic. They reference
# lookup models for standardized values and represent the primary entities
# of the system (e.g., deployments, LLM models, GPU configurations).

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
    hidden_size             = models.IntegerField()
    head_dim                = models.IntegerField()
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
    name                      = models.CharField(max_length=64, unique=True)            # BM.GPU.H100.8
    gpu_arch                  = models.ForeignKey(GPUArch, on_delete=models.PROTECT)
    vram_gb                   = models.IntegerField(help_text="Memory per GPU in GB")
    gpus_per_node             = models.IntegerField(help_text="Number of GPUs per node")
    system_memory_gb          = models.IntegerField(help_text="System RAM in GB")
    interconnect_type         = models.ForeignKey(InterconnectType, on_delete=models.PROTECT)
    rdma_bandwidth_gbps       = models.IntegerField(null=True, blank=True, help_text="RDMA bandwidth in Gbps")
    estimated_cost_per_hour   = models.FloatField(help_text="Estimated cost per hour in USD")
    has_nvlink                = models.BooleanField(default=False)
    supports_mig              = models.BooleanField(default=False)
    availability_tier         = models.CharField(max_length=16, choices=[
        ('high', 'High'),
        ('medium', 'Medium'), 
        ('low', 'Low')
    ], default='medium')
    # GPU specifications for performance calculation
    memory_bandwidth_gbps     = models.IntegerField(null=True, blank=True, help_text="Memory bandwidth in GB/s")
    compute_tflops            = models.FloatField(null=True, blank=True, help_text="Peak compute performance in TFLOPS")
    region                    = models.CharField(max_length=32)
    local_nvme_gb             = models.IntegerField()

    @property
    def total_gpu_memory_gb(self):
        """Total GPU memory across all GPUs in the shape"""
        return self.vram_gb * self.gpus_per_node
    
    @property
    def memory_per_dollar_hour(self):
        """Memory per dollar per hour efficiency metric"""
        return self.total_gpu_memory_gb / self.estimated_cost_per_hour if self.estimated_cost_per_hour > 0 else 0
    
    @property
    def performance_score(self):
        """
        Calculate performance score based on objective GPU specifications.
        Higher score = better performance.
        """
        # Architecture generation scores (newer = better)
        arch_scores = {
            'SM75': 1.0,   # T4 generation
            'SM80': 2.0,   # A100/A10 generation  
            'SM89': 2.2,   # L40S generation
            'SM90': 3.0,   # H100/H200 generation
            'MI300X': 2.8, # AMD MI300X
        }
        
        # Base score from architecture
        arch_score = arch_scores.get(self.gpu_arch.code, 1.0)
        
        # Memory capacity contribution (normalized to 0-1 scale)
        # 24GB = baseline, scales logarithmically to handle wide range
        memory_score = min(2.0, (self.vram_gb / 24.0) ** 0.5)
        
        # Memory bandwidth contribution (if available)
        bandwidth_score = 1.0
        if self.memory_bandwidth_gbps:
            # Normalize around 1TB/s baseline
            bandwidth_score = min(2.0, (self.memory_bandwidth_gbps / 1000.0) ** 0.5)
        
        # Compute performance contribution (if available)  
        compute_score = 1.0
        if self.compute_tflops:
            # Normalize around 100 TFLOPS baseline
            compute_score = min(2.0, (self.compute_tflops / 100.0) ** 0.5)
        
        # Interconnect quality bonus
        interconnect_bonus = {
            'none': 0.0,
            'pcie': 0.1,
            'nvlink': 0.3,
            'nvlink4': 0.5,
            'infinity_fabric': 0.4
        }.get(self.interconnect_type.code, 0.0)
        
        # Combined score: architecture is primary factor, others are multipliers/bonuses
        performance_score = arch_score * memory_score * bandwidth_score * compute_score + interconnect_bonus
        
        return round(performance_score, 2)

    def __str__(self):
        return f"{self.name} ({self.vram_gb}GB x{self.gpus_per_node})"


class DeploymentOption(models.Model):
    """
    Represents a deployment configuration option for an LLM model
    """
    shape                     = models.ForeignKey(GPUShape, on_delete=models.CASCADE)
    strategy                  = models.ForeignKey(DeploymentStrategy, on_delete=models.PROTECT)
    tensor_parallel_size      = models.IntegerField(default=1)
    pipeline_parallel_size    = models.IntegerField(default=1)
    memory_utilization        = models.FloatField(help_text="Memory utilization ratio (0-1)")
    estimated_cost_per_hour   = models.FloatField(help_text="Total estimated cost per hour")
    performance_tier          = models.CharField(max_length=16, choices=[
        ('premium', 'Premium'),
        ('high', 'High'),
        ('good', 'Good'),
        ('basic', 'Basic')
    ])
    reasoning                 = models.TextField(help_text="Explanation for this deployment option")
    nodes_required            = models.IntegerField(default=1)
    created_at                = models.DateTimeField(default=timezone.now)
    
    # Optional: link to specific model if we want to store per-model recommendations
    model                     = models.ForeignKey(LLMModel, on_delete=models.CASCADE, null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.shape.name} - {self.strategy.code} ({self.nodes_required} nodes)"

