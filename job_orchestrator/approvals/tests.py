from django.test import TestCase
from django.utils import timezone

from jobs.models import Job, JobStatus, CommandType
from .models import Approval

class ApprovalModelTest(TestCase):
    def setUp(self):
        self.cmd = CommandType.objects.create(id=60, name='DEPLOY', requires_approval=True)
        self.job = Job.objects.create(
            external_id='approval-test',
            signature='b'*64,
            command_type=self.cmd,
            status=JobStatus.WAIT_APPROVAL
        )

    def test_create_approval(self):
        approval = Approval.objects.create(job=self.job, status='PENDING')
        self.assertEqual(approval.status, 'PENDING')
        self.assertIsNone(approval.approved_at)

    def test_approve(self):
        approval = Approval.objects.create(job=self.job, status='PENDING')
        approval.status = 'APPROVED'
        approval.approved_by = 'admin'
        approval.approved_at = timezone.now()
        approval.save()
        self.assertEqual(approval.status, 'APPROVED')
        self.assertIsNotNone(approval.approved_at)