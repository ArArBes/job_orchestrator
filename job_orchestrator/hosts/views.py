from django.db.models import Prefetch
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response

from jobs.serializers import IdsCommandTypeSerializer
from .models import Host, HostCommandBlock
from .services import HostService
from .serializers import HostCommandBlockResponseSerializer


class HostsListView(APIView):
    def get(self, request):
        hosts = Host.objects.prefetch_related(
            Prefetch("hostcommandblock_set", queryset=HostCommandBlock.objects.select_related("command_type"),
                     to_attr="blocks")
        ).filter(is_active=True)
        serializer = HostCommandBlockResponseSerializer(hosts, many=True)
        return Response(serializer.data)


class HostCommandBlockView(APIView):
    def get(self, request, host_id):
        host = HostService.get_host_with_command_blocks(host_id)
        serializer = HostCommandBlockResponseSerializer(host)

        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, host_id):
        serializer = IdsCommandTypeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        command_type_ids = serializer.validated_data["command_type_ids"]
        host = HostService.set_host_command_blocks(host_id, command_type_ids)
        serializer = HostCommandBlockResponseSerializer(host)

        return Response(serializer.data, status=status.HTTP_200_OK)


class DeleteHostCommandBlock(APIView):
    def delete(self, request, host_id, command_type_id):
        unblocked = HostService.delete_host_command_block(host_id, command_type_id)
        return Response(
            {"message": "Block removed", "unblocked_executions": unblocked},
            status=status.HTTP_200_OK
        )

