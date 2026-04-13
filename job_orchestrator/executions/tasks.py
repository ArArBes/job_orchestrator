import logging
from celery import shared_task
from django.core.cache import cache
from django.utils import timezone
from django.shortcuts import get_object_or_404

from jobs.models import Job
from core.services.agent_simulator import fake_agent_call
from .models import Execution

logger = logging.getLogger('executions')


def acquire_host_lock(host_id: int, timeout: int = 300) -> bool:
    lock_key = f"host_lock:{host_id}"
    return cache.add(lock_key, True, timeout)


def release_host_lock(host_id: int):
    cache.delete(f"host_lock:{host_id}")


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    soft_time_limit=30,
    time_limit=35
)
def run_execution(self, execution_id: int):
    execution = get_object_or_404(
        Execution.objects.select_related('job', 'job__command_type'),
        id=execution_id
    )
    job = execution.job
    command_name = job.command_type.name

    if execution.status not in [Execution.Status.QUEUED, Execution.Status.RETRY]:
        logger.info(f"Execution {execution_id} already in state {execution.status}, skipping")
        return

    now = timezone.now()
    updated = Execution.objects.filter(
        id=execution_id,
        status__in=[Execution.Status.QUEUED, Execution.Status.RETRY]
    ).update(status=Execution.Status.RUNNING, started_at=now)

    if not updated:
        logger.warning(f"Execution {execution_id} was taken by another worker")
        return

    execution.status = Execution.Status.RUNNING
    execution.started_at = now

    if not acquire_host_lock(execution.host):
        Execution.objects.filter(id=execution_id).update(
            status=Execution.Status.QUEUED,
            started_at=None
        )
        self.retry(countdown=10)
        return

    try:
        result = fake_agent_call(
            host_id=execution.host,
            command=command_name
        )
        execution.status = Execution.Status.SUCCESS
        execution.logs = result.get('output', '')
    except (TimeoutError, ConnectionError) as e:
        execution.retries += 1
        if execution.retries >= 3:
            execution.status = Execution.Status.FAILED
            execution.logs = f"Permanent failure: {str(e)}"
        else:
            execution.status = Execution.Status.RETRY
            execution.logs = f"Retryable error ({execution.retries}/3): {str(e)}"
            execution.finished_at = timezone.now()
            execution.save(update_fields=['status', 'logs', 'retries', 'finished_at'])
            self.retry(exc=e, countdown=60 * execution.retries)
            return
    except Exception as e:
        execution.status = Execution.Status.FAILED
        execution.logs = str(e)
    finally:
        release_host_lock(execution.host)
    execution.finished_at = timezone.now()
    execution.save(update_fields=['status', 'logs', 'retries', 'finished_at'])
