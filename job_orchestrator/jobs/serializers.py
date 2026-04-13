from rest_framework import serializers

from .models import CommandType
from hosts.serializers import HostSelectorSerializer


class JobSerializer(serializers.Serializer):
    external_id = serializers.CharField()
    command_type = serializers.SlugRelatedField(
        slug_field='name',
        queryset=CommandType.objects.all()
    )
    hosts_selector = HostSelectorSerializer()
    params = serializers.JSONField(default=dict)

class IdsCommandTypeSerializer(serializers.Serializer):
    command_type_ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=False,
        help_text="Список ID типов команд для блокировки"
    )

class JobAggregateStatusSerializer(serializers.Serializer):
    job_id = serializers.UUIDField()
    status = serializers.CharField()
    total = serializers.IntegerField()
    success = serializers.IntegerField()
    failed = serializers.IntegerField()
    running = serializers.IntegerField()
    pending = serializers.IntegerField()
    blocked = serializers.IntegerField()
    cancelled = serializers.IntegerField()
    progress_percent = serializers.FloatField()