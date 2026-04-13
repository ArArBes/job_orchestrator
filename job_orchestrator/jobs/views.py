from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError, NotFound

from outbox.models import OutboxEvent
from hosts.validators import validate_host_selectors
from jobs.models import JobStatus
from executions.models import Execution
from approvals.services import JobApprovalService
from .models import Job, JobStatus
from .serializers import JobSerializer, JobAggregateStatusSerializer
from .services import JobService


class Webhook(APIView):
    def post(self, request):
        serializer = JobSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            job_id = JobService.create_job(serializer.validated_data)
        except ValidationError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_409_CONFLICT
            )

        return Response(
            {"job_id": job_id},
            status=status.HTTP_201_CREATED
        )


class CancelJobAPIView(APIView):
    def post(self, request, job_id):
        job = get_object_or_404(Job, id=job_id)
        if job.status in [JobStatus.SUCCESS, JobStatus.FAILED, JobStatus.CANCELLED]:
            return Response({"detail": "Cannot cancel job in terminal state"}, status=400)
        with transaction.atomic():
            job.status = JobStatus.CANCELLED
            job.save()
            Execution.objects.filter(job=job, status__in=['QUEUED', 'RUNNING', 'RETRY']).update(status='CANCELLED')
        return Response({"status": "cancelled"})


class JobAggregateStatusView(APIView):
    def get(self, request, job_id):
        try:
            job = Job.objects.get(id=job_id)
        except Job.DoesNotExist:
            raise NotFound("Job not found")

        agg = Execution.objects.filter(job=job).aggregate(
            total=Count('id'),
            success=Count('id', filter=Q(status=Execution.Status.SUCCESS)),
            failed=Count('id', filter=Q(status=Execution.Status.FAILED)),
            running=Count('id', filter=Q(status=Execution.Status.RUNNING)),
            queued=Count('id', filter=Q(status=Execution.Status.QUEUED)),
            retry=Count('id', filter=Q(status=Execution.Status.RETRY)),
            blocked=Count('id', filter=Q(status=Execution.Status.BLOCKED)),
            cancelled=Count('id', filter=Q(status=Execution.Status.CANCELLED)),
        )
        pending = agg['queued'] + agg['retry']
        total = agg['total']
        success = agg['success']
        progress = (success / total * 100) if total > 0 else 0.0

        data = {
            'job_id': job.id,
            'status': job.status,
            'total': total,
            'success': agg['success'],
            'failed': agg['failed'],
            'running': agg['running'],
            'pending': pending,
            'blocked': agg['blocked'],
            'cancelled': agg['cancelled'],
            'progress_percent': round(progress, 2),
        }
        serializer = JobAggregateStatusSerializer(data)
        return Response(serializer.data)
