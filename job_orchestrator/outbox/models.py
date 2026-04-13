from django.db import models
from django.utils import timezone
from uuid import uuid4

class OutboxEvent(models.Model):
    class EventType(models.TextChoices):
        JOB_CREATED = "JOB_CREATED", "Job created"
        JOB_APPROVED = "JOB_APPROVED", "Job approved"
        JOB_CANCELLED = "JOB_CANCELLED", "Job canceled"

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        PROCESSED = "PROCESSED", "Processed successfully"
        FAILED = "FAILED", "Failed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid4,
        editable=False
    )

    event_type = models.CharField(
        max_length=50,
        choices=EventType.choices
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
        db_index=True
    )

    job_id = models.UUIDField(db_index=True)
    payload = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=5)
    last_error = models.TextField(blank=True, default="")

    class Meta:
        unique_together = ('event_type', 'job_id')
        indexes = [
            models.Index(fields=["status", "created_at"]),
        ]

    def mark_processed(self):
        self.status = self.Status.PROCESSED
        self.processed_at = timezone.now()
        self.save(update_fields=["status", "processed_at"])

    def mark_failed(self, error: str):
        self.status = self.Status.FAILED
        self.last_error = error
        self.attempts += 1
        self.save(update_fields=["status", "last_error", "attempts"])