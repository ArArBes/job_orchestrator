import logging

from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from jobs.models import Job, JobStatus
from outbox.models import OutboxEvent

from .models import Approval

logger = logging.getLogger('approvals')


class JobApprovalService:

    @staticmethod
    def _get_job(job_id):
        return get_object_or_404(
            Job.objects.select_related('command_type', 'approval'),
            id=job_id
        )

    @staticmethod
    def _check_status_and_approval(job, target_status, action):
        if job.status == target_status:
            raise ValidationError(f"Job already {action}ed")
        if job.status != JobStatus.WAIT_APPROVAL:
            raise ValidationError(f"Job cannot be {action}ed in status '{job.status}'")
        if not job.command_type.requires_approval:
            raise ValidationError(f"Command '{job.command_type.name}' does not require approval")

    @classmethod
    def process_approval(cls, job_id, user, action):
        job = cls._get_job(job_id)
        target_status = JobStatus.APPROVED if action == 'approve' else JobStatus.CANCELLED
        cls._check_status_and_approval(job, target_status, action)

        approval = job.approval
        if approval is None:
            approval = Approval.objects.create(job=job, status=Approval.Status.PENDING)

        with transaction.atomic():
            job.status = JobStatus.APPROVED if action == 'approve' else JobStatus.CANCELLED
            job.save(update_fields=['status', 'updated_at'])

            if action == 'approve':
                approval.status = Approval.Status.APPROVED
                approval.approved_by = user
                approval.approved_at = timezone.now()
                approval.save(update_fields=['status', 'approved_by', 'approved_at', 'updated_at'])
                event_type = OutboxEvent.EventType.JOB_APPROVED
                payload = {"job_id": str(job.id), "approved_by": user}
            else:
                approval.status = Approval.Status.REJECTED
                approval.rejected_by = user
                approval.rejected_at = timezone.now()
                approval.save(update_fields=['status', 'rejected_by', 'rejected_at', 'updated_at'])
                event_type = OutboxEvent.EventType.JOB_CANCELLED
                payload = {"job_id": str(job.id), "rejected_by": user}

            OutboxEvent.objects.create(event_type=event_type, job_id=job.id, payload=payload)

        logger.info(f"Job {job_id} {action}d by {user}")
        return job
