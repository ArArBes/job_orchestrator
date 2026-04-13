from django.core.exceptions import ValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import JobApprovalService


class ApproveJobAPIView(APIView):
    def post(self, request, job_id):
        user = 'user'
        try:
            job = JobApprovalService.process_approval(job_id, user, 'approve')
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        approval = job.approval
        return Response({
            "status": "approved",
            "job_id": str(job.id),
            "approved_at": approval.approved_at,
            "approved_by": approval.approved_by
        }, status=status.HTTP_200_OK)


class RejectJobAPIView(APIView):
    def post(self, request, job_id):
        user = 'user'
        try:
            job = JobApprovalService.process_approval(job_id, user, 'reject')
        except ValidationError as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)

        approval = job.approval
        return Response({
            "status": "rejected",
            "job_id": str(job.id),
            "rejected_at": approval.rejected_at,
            "rejected_by": approval.rejected_by
        }, status=status.HTTP_200_OK)
