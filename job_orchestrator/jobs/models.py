from django.db import models
from uuid import uuid4


class CommandType(models.Model):
    id = models.IntegerField(primary_key=True)
    name = models.CharField(max_length=30, unique=True)
    requires_approval = models.BooleanField()

    def __str__(self):
        return self.name


class JobStatus(models.TextChoices):
    NEW = "NEW", "New"
    WAIT_APPROVAL = "WAIT_APPROVAL", "Wait approval"
    APPROVED = "APPROVED", "Approved"
    RUNNING = "RUNNING", "Running"
    SUCCESS = "SUCCESS", "Success"
    FAILED = "FAILED", "Failed"
    CANCELLED = "CANCELLED", "Cancelled"


class Job(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid4
    )

    external_id = models.CharField(
        max_length=255,
        unique=True,
        help_text="Ключ из внешней системы"
    )

    signature = models.CharField(max_length=64, unique=True, db_index=True)

    command_type = models.ForeignKey(
        CommandType,
        on_delete=models.SET_NULL,
        null=True,
        help_text="Тип команды, которую необходимо выполнить"
    )

    params = models.JSONField(
        default=dict,
        help_text="Параметры команды"
    )

    status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.NEW,
        help_text="Текущий статус жизненного цикла задачи"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Время создания задачи"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Время последнего обновления задачи"
    )

    dispatched_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)


class JobHost(models.Model):
    id = models.IntegerField(primary_key=True)

    job = models.ForeignKey(
        "Job",
        on_delete=models.CASCADE,
        related_name="job_hosts"
    )

    host = models.ForeignKey(
        "hosts.Host",
        on_delete=models.CASCADE,
        related_name="host_jobs"
    )

    class Meta:
        unique_together = ("job", "host")
