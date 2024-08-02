import logging
from django.db import models
from django.utils import timezone

from api.control_plane.cmd import CorrinoCmd
from utils import CmdUtil
from utils.utils_json_encoder import CustomJSONEncoder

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
        return CorrinoCmd(self.command)

    def is_state_active(self):
        return self.state in [Deployment.States.ACTIVE]

    @staticmethod
    def create_entry(cmd : CorrinoCmd, uuid, state=States.ACTIVE):
        entry = Deployment()
        entry.state = state
        entry.uuid = uuid
        entry.command = CmdUtil.to_json(cmd)
        entry.save()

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
    def get_all_entries ():
        result = Deployment.objects.all()
        return result

    @staticmethod
    def get_active_entries ():
        result = Deployment.objects.filter(state=Deployment.States.ACTIVE)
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
    def update_entry(cmd : CorrinoCmd):
        entry = Deployment.objects.get(pk=cmd.get_key())
        entry.command = cmd.get_dict()
        entry.save()
        return entry

    @staticmethod
    def update_cmd_state(cmd : CorrinoCmd, state):
        entry = Deployment.objects.get(pk=cmd.get_key())
        entry.command = cmd.get_dict()
        entry.state = state
        entry.save()
        return entry

    @staticmethod
    def update_cmd_active(cmd : CorrinoCmd):
        return Deployment.update_cmd_state(cmd, Deployment.States.ACTIVE)

    @staticmethod
    def update_cmd_completed(cmd : CorrinoCmd):
        return Deployment.update_cmd_state(cmd, Deployment.States.COMPLETED)

    @staticmethod
    def update_cmd_scheduled(cmd : CorrinoCmd):
        return Deployment.update_cmd_state(cmd, Deployment.States.SCHEDULED)

    @staticmethod
    def update_cmd_suspended(cmd : CorrinoCmd):
        return Deployment.update_cmd_state(cmd, Deployment.States.SUSPENDED)

    @staticmethod
    def update_cmd_failed(cmd : CorrinoCmd):
        return Deployment.update_cmd_state(cmd, Deployment.States.FAILED)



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