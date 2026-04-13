from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ListAPIView
from django.shortcuts import get_object_or_404

from executions.serializers import ExecutionDetailSerializer
from jobs.models import Job
from .models import Execution


class JobExecutionsListView(ListAPIView):
    serializer_class = ExecutionDetailSerializer

    def get_queryset(self):
        job_id = self.kwargs['job_id']
        get_object_or_404(Job, id=job_id)
        queryset = Execution.objects.filter(job_id=job_id).select_related('host')
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        return queryset


class ExecutionLogsView(APIView):
    def get(self, request, execution_id):
        execution = get_object_or_404(
            Execution.objects.only('id', 'job_id', 'host_id', 'logs'),
            id=execution_id
        )
        return Response({
            'execution_id': execution.id,
            'job_id': execution.job,
            'host_id': execution.host,
            'logs': execution.logs or ''
        })
