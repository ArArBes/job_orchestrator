from django.test import TestCase
from rest_framework.test import APIClient
from unittest.mock import patch

from executions.models import Execution
from hosts.models import Host
from .models import CommandType, Job
from .services import JobService
from outbox.tasks import dispatch_outbox_events


class CommandTypeModelTest(TestCase):
    def test_create_command_type(self):
        cmd = CommandType.objects.create(id=10, name='TEST_CMD', requires_approval=True)
        self.assertEqual(cmd.name, 'TEST_CMD')
        self.assertTrue(cmd.requires_approval)

    def test_command_type_str(self):
        cmd = CommandType.objects.create(id=11, name='PING', requires_approval=False)
        self.assertEqual(str(cmd), 'PING')


class JobServiceTest(TestCase):
    def setUp(self):
        self.cmd = CommandType.objects.create(id=40, name='PING', requires_approval=False)

    def test_build_signature_consistency(self):
        sig1 = JobService.build_job_signature('PING', [1, 2], {'a': 1})
        sig2 = JobService.build_job_signature('PING', [1, 2], {'a': 1})
        self.assertEqual(sig1, sig2)

    def test_build_signature_different_params(self):
        sig1 = JobService.build_job_signature('PING', [1], {'a': 1})
        sig2 = JobService.build_job_signature('PING', [1], {'a': 2})
        self.assertNotEqual(sig1, sig2)

    def test_build_signature_different_hosts(self):
        sig1 = JobService.build_job_signature('PING', [1], {})
        sig2 = JobService.build_job_signature('PING', [1, 2], {})
        self.assertNotEqual(sig1, sig2)

    def test_build_signature_different_command(self):
        sig1 = JobService.build_job_signature('PING', [1], {})
        sig2 = JobService.build_job_signature('DEPLOY', [1], {})
        self.assertNotEqual(sig1, sig2)


class HappyPathIntegrationTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.host = Host.objects.create(id=1, hostname='test-host', is_active=True)
        self.cmd = CommandType.objects.create(id=1, name='PING', requires_approval=False)

    @patch('executions.tasks.fake_agent_call')
    def test_happy_path_job_created_to_success(self, mock_agent):
        mock_agent.return_value = {
            'status': 'success',
            'output': 'pong',
            'exit_code': 0
        }

        payload = {
            'external_id': 'happy-test-001',
            'command_type': 'PING',
            'hosts_selector': {'type': 'id', 'values': [1]},
            'params': {}
        }
        response = self.client.post('/api/v1/webhook/jobs', payload, format='json')
        self.assertEqual(response.status_code, 201)
        job_id = response.data['job_id']
        job = Job.objects.get(id=job_id)

        dispatch_outbox_events()

        execution = Execution.objects.filter(job=job, host=self.host).first()
        self.assertIsNotNone(execution)
        self.assertEqual(execution.status, 'SUCCESS')
        self.assertIn('pong', execution.logs)

        status_response = self.client.get(f'/api/v1/jobs/{job.id}')
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.data['success'], 1)
