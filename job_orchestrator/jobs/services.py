import hashlib
import json
import logging
from django.db import transaction
from rest_framework.exceptions import ValidationError

from .models import Job, JobHost, JobStatus
from outbox.models import OutboxEvent
from hosts.models import HostCommandBlock
from approvals.models import Approval

logger = logging.getLogger('jobs')


class JobService:

    @staticmethod
    @transaction.atomic
    def create_job(data: dict) -> int:
        selector = data["hosts_selector"]
        host_ids = selector.get("values", [])
        command_type = data["command_type"]

        signature = JobService.build_job_signature(
            command_type=command_type.name,
            host_ids=host_ids,
            params=data.get("params", {})
        )

        existing_job = Job.objects.filter(
            external_id=data["external_id"]
        ).first()

        if existing_job:
            if existing_job.signature == signature:
                return existing_job.id

            raise ValidationError("Same external_id, different payload")

        job = Job.objects.create(
            external_id=data["external_id"],
            command_type=command_type,
            params=data.get("params", {}),
            signature=signature,
            status=JobStatus.NEW,
        )

        if selector["type"] == "id":
            for i in range(0, len(host_ids), 100):
                chunk = host_ids[i:i + 100]
                JobHost.objects.bulk_create([
                    JobHost(job=job, host_id=hid)
                    for hid in chunk
                ], ignore_conflicts=True)

        if command_type.requires_approval:
            job.status = JobStatus.WAIT_APPROVAL
            job.save(update_fields=["status"])

            Approval.objects.create(
                job=job,
                status=Approval.Status.PENDING,
                requested_by="system"
            )

            return job.id

        OutboxEvent.objects.create(
            event_type=OutboxEvent.EventType.JOB_CREATED,
            status=OutboxEvent.Status.NEW,
            job_id=job.id,
            payload={"job_id": str(job.id)},
        )

        return job.id

    @staticmethod
    def build_job_signature(command_type: str, host_ids: list[int], params: dict) -> str:
        normalized = {
            "command_type": command_type,
            "host_ids": sorted(host_ids),
            "params": json.dumps(params, sort_keys=True)
        }

        raw = json.dumps(normalized, sort_keys=True, separators=(",", ":"))

        return hashlib.sha256(raw.encode()).hexdigest()

    @staticmethod
    def get_host_ids_for_job(job: Job) -> list[int]:
        return list(job.job_hosts.values_list('host_id', flat=True))



