import logging
from celery import shared_task, group
from django.db import transaction, OperationalError, InterfaceError
from django.utils import timezone

from executions.models import Execution
from executions.tasks import run_execution
from hosts.services import HostService
from .models import Job, JobStatus
from .services import JobService

logger = logging.getLogger('jobs')


@shared_task(
    bind=True,
    autoretry_for=(OperationalError, InterfaceError, ConnectionError, TimeoutError),
    retry_backoff=10,
    max_retries=5,
    retry_jitter=True,
    soft_time_limit=60,
    time_limit=75
)
def dispatch_job(self, job_id):
    try:
        with transaction.atomic():
            job = Job.objects.select_for_update().get(id=job_id)
            if job.dispatched_at:
                logger.warning(f"Job {job_id} already dispatched")
                return

            host_ids = JobService.get_host_ids_for_job(job)
            if not host_ids:
                job.dispatched_at = timezone.now()
                job.status = JobStatus.CANCELLED
                job.save(update_fields=['dispatched_at', 'status'])
                return

            blocked_hosts = HostService.get_blocked_hosts(host_ids, job.command_type)

            executions_to_create = []
            queued_hosts = []
            for hid in host_ids:
                if hid in blocked_hosts:
                    status = Execution.Status.BLOCKED
                else:
                    status = Execution.Status.QUEUED
                    queued_hosts.append(hid)
                executions_to_create.append(Execution(job=job, host_id=hid, status=status))

            Execution.objects.bulk_create(executions_to_create, ignore_conflicts=True)

            job_data = {
                'id': job.id,
                'queued_hosts': queued_hosts
            }
    except Exception as e:
        if self.request.retries >= self.max_retries:
            Job.objects.filter(id=job_id).update(status=JobStatus.FAILED, error_message=str(e))
            logger.error(f"Job {job_id} failed after {self.max_retries} retries. Error: {e}")
        else:
            logger.warning(f"Job {job_id} failed, retry {self.request.retries + 1}/{self.max_retries}. Error: {e}")
        raise

    if job_data['queued_hosts']:
        try:
            queued_execs = Execution.objects.filter(
                job_id=job_data['id'],
                host_id__in=job_data['queued_hosts'],
                status=Execution.Status.QUEUED
            ).only('id')
            exec_ids = list(queued_execs.values_list('id', flat=True))

            chunk_size = 100
            for i in range(0, len(exec_ids), chunk_size):
                chunk = exec_ids[i:i + chunk_size]
                group(run_execution.s(eid) for eid in chunk).apply_async()
            logger.info(f"Job {job_data['id']}: {len(exec_ids)} executions queued")
        except Exception as e:
            logger.exception(f"Failed to queue executions for job {job_data['id']}")
            raise

    try:
        with transaction.atomic():
            job = Job.objects.select_for_update().get(id=job_data['id'])
            if not job.dispatched_at:
                job.dispatched_at = timezone.now()
                job.status = JobStatus.RUNNING
                job.save(update_fields=['dispatched_at', 'status'])

                waiting_time = (timezone.now() - job.created_at).total_seconds()
                logger.info(f"Job {job.id} marked as dispatched. Waiting time: {waiting_time:.2f}s")
            else:
                logger.warning(f"Job {job_data['id']} already marked as dispatched")
    except Exception as e:
        logger.exception(f"Failed to set dispatched_at for job {job_data['id']}")
        raise
