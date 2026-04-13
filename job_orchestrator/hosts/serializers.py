from rest_framework import serializers

from .models import Host
from .validators import validate_host_selectors


class HostSelectorSerializer(serializers.Serializer):
    TYPES = ("id", "hostname")
    type = serializers.ChoiceField(choices=TYPES)
    values = serializers.ListField()

    def validate(self, attrs):
        if not attrs["values"]:
            raise serializers.ValidationError("hosts_selector.values cannot be empty")

        attrs["values"] = validate_host_selectors(
            attrs["values"],
            attrs["type"]
        )
        return attrs

class HostCommandBlockResponseSerializer(serializers.ModelSerializer):
    blocked_commands = serializers.SerializerMethodField()

    class Meta:
        model = Host
        fields = ("id", "hostname", "blocked_commands")

    def get_blocked_commands(self, obj):
        return [block.command_type.name for block in obj.blocks]
