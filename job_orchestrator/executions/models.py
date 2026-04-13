from django.db import models


class Execution(models.Model):
    class Status(models.TextChoices):
        QUEUED = 'QUEUED'
        RUNNING = 'RUNNING'
        SUCCESS = 'SUCCESS'
        FAILED = 'FAILED'
        TIMEOUT = 'TIMEOUT'
        BLOCKED = 'BLOCKED'
        RETRY = 'RETRY'
        CANCELLED = 'CANCELLED'

    id = models.IntegerField(primary_key=True)
    host = models.ForeignKey('hosts.Host', on_delete=models.CASCADE, related_name='executions')
    job = models.ForeignKey('jobs.Job', on_delete=models.CASCADE, related_name='executions')

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.QUEUED
    )

    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    retries = models.IntegerField(default=0)
    logs = models.TextField(blank=True, default="")

    class Meta:
        unique_together = ("job", "host")
        indexes = [
            models.Index(fields=['job_id', 'status']),
            models.Index(fields=['host_id', 'status']),
        ]
