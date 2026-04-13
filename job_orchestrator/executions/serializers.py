from rest_framework import serializers

from hosts.serializers import HostSelectorSerializer
from .models import Execution


class ExecutionDetailSerializer(serializers.ModelSerializer):
    host = HostSelectorSerializer(read_only=True)
    job_id = serializers.UUIDField(source='job.id', read_only=True)

    class Meta:
        model = Execution
        fields = [
            'id', 'job_id', 'host', 'status', 'logs', 'retries',
            'started_at', 'finished_at'
        ]
