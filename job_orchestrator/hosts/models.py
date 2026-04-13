from django.db import models

from jobs.models import CommandType


class Host(models.Model):
    id = models.IntegerField(primary_key=True)
    hostname = models.CharField(max_length=255, unique=True)
    is_active = models.BooleanField(default=True)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)


class HostCommandBlock(models.Model):
    host = models.ForeignKey(Host, on_delete=models.CASCADE)
    command_type = models.ForeignKey(CommandType, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("host", "command_type")
