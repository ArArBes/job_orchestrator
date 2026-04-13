from django.test import TestCase
from uuid import uuid4

from .models import OutboxEvent


class OutboxEventTest(TestCase):
    def test_create_outbox_event(self):
        event = OutboxEvent.objects.create(
            event_type='JOB_CREATED',
            job_id=uuid4(),
            payload={'job_id': 'test'}
        )
        self.assertEqual(event.status, 'NEW')
        self.assertEqual(event.attempts, 0)

    def test_mark_processed(self):
        event = OutboxEvent.objects.create(event_type='JOB_CREATED', job_id=uuid4())
        event.mark_processed()
        self.assertEqual(event.status, 'PROCESSED')
        self.assertIsNotNone(event.processed_at)

    def test_mark_failed(self):
        event = OutboxEvent.objects.create(event_type='JOB_CREATED', job_id=uuid4())
        event.mark_failed('connection error')
        self.assertEqual(event.status, 'FAILED')
        self.assertEqual(event.attempts, 1)
        self.assertEqual(event.last_error, 'connection error')