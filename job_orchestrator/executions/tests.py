from django.test import TestCase

from jobs.models import Job, JobStatus, CommandType
from hosts.models import Host
from .models import Execution


class ExecutionModelTest(TestCase):
    def setUp(self):
        self.host = Host.objects.create(id=401, hostname='exec-host')
        self.cmd = CommandType.objects.create(id=50, name='PING', requires_approval=False)
        self.job = Job.objects.create(
            external_id='exec-test',
            signature='a' * 64,
            command_type=self.cmd,
            status=JobStatus.NEW
        )

    def test_create_execution(self):
        execution = Execution.objects.create(job=self.job, host=self.host, status='QUEUED')
        self.assertEqual(execution.status, 'QUEUED')
        self.assertIsNotNone(execution.created_at)

    def test_unique_job_host(self):
        Execution.objects.create(job=self.job, host=self.host)
        with self.assertRaises(Exception):
            Execution.objects.create(job=self.job, host=self.host)
