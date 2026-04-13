import logging
from celery import shared_task
from django.db import transaction
from django.db.models import Q, F
from django.utils import timezone

from jobs.models import Job
from jobs.tasks import dispatch_job
from .models import OutboxEvent

logger = logging.getLogger('outbox')


@shared_task
def dispatch_outbox_events():
    processed_count = 0
    failed_count = 0

    with transaction.atomic():
        events = list(
            OutboxEvent.objects
            .select_for_update(skip_locked=True)
            .filter(
                Q(status=OutboxEvent.Status.NEW) |
                Q(status=OutboxEvent.Status.FAILED, attempts__lt=F('max_attempts'))
            )
            .order_by('created_at')[:100]
        )

        if not events:
            logger.debug("No outbox events to process")
            return

        logger.info(f"Processing {len(events)} outbox events")

    for event in events:
        waiting_time = (timezone.now() - event.created_at).total_seconds()

        start_time = timezone.now()
        try:
            if not Job.objects.filter(id=event.job_id).exists():
                raise ValueError(f"Job {event.job_id} does not exist")

            dispatch_job.delay(str(event.job_id))
            event.mark_processed()
            processed_count += 1
            processing_time = (timezone.now() - start_time).total_seconds()
            logger.info(
                f"Event {event.id} done. Job {event.job_id}, {waiting_time:.1f}s({processing_time:.2f}s)")

        except Exception as e:
            event.mark_failed(str(e))
            failed_count += 1
            logger.error(f"Event {event.id} fail {event.attempts}/{event.max_attempts}, {waiting_time:.1f}s. {e}")

            if event.attempts >= event.max_attempts:
                logger.critical(f"Event {event.id} dead. Job {event.job_id}")

    logger.info(f"Outbox: {processed_count} ok, {failed_count} fail")
    return {'processed': processed_count, 'failed': failed_count}
