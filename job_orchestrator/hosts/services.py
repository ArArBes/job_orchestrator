import logging

from celery import group
from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404

from jobs.models import CommandType
from executions.tasks import run_execution
from executions.models import Execution
from .models import Host, HostCommandBlock

logger = logging.getLogger(__name__)
logger_jobs = logging.getLogger('jobs')


class HostService:
    @staticmethod
    def get_host_with_command_blocks(host_id: int) -> Host:
        host = get_object_or_404(
            Host.objects.prefetch_related(
                Prefetch(
                    "hostcommandblock_set",
                    queryset=HostCommandBlock.objects.select_related("command_type"),
                    to_attr="blocks"
                )
            ),
            id=host_id,
            is_active=True
        )

        return host

    @staticmethod
    def create_host_command_block(host: Host, command_type_ids: list) -> None:
        blocks = [
            HostCommandBlock(
                host=host,
                command_type_id=ct_id
            )
            for ct_id in command_type_ids
        ]

        HostCommandBlock.objects.bulk_create(
            blocks,
            ignore_conflicts=True
        )

    @classmethod
    def set_host_command_blocks(cls, host_id: int, command_type_ids: list) -> Host:
        with transaction.atomic():
            host = get_object_or_404(Host, pk=host_id, is_active=True)
            HostCommandBlock.objects.filter(host=host).delete()
            cls.create_host_command_block(host, command_type_ids)

            cls.create_host_command_block(host, command_type_ids)

            return cls.get_host_with_command_blocks(host_id)

    @staticmethod
    def delete_host_command_block(host_id: int, command_type_id: int) -> int:
        with transaction.atomic():
            host = get_object_or_404(Host, id=host_id, is_active=True)
            command_type = get_object_or_404(CommandType, id=command_type_id)

            deleted, _ = HostCommandBlock.objects.filter(
                host=host, command_type=command_type
            ).delete()

            if not deleted:
                return 0

            blocked_execs = Execution.objects.filter(
                host_id=host_id,
                job__command_type=command_type,
                status=Execution.Status.BLOCKED
            ).select_related('job')

            if not blocked_execs.exists():
                return 0

            updated = blocked_execs.update(status=Execution.Status.QUEUED, started_at=None)
            logger.info(f"Unblocked {updated} executions for host {host_id}, command {command_type.name}")

            exec_ids = list(blocked_execs.values_list('id', flat=True))
            first_exec = blocked_execs.first()
            job_id = first_exec.job if first_exec else None

            def send_tasks():
                chunk_size = 100
                for i in range(0, len(exec_ids), chunk_size):
                    chunk = exec_ids[i:i + chunk_size]
                    group(run_execution.s(eid) for eid in chunk).apply_async()
                logger.info(f"Unblocked {len(exec_ids)} executions queued for job {job_id}")

            transaction.on_commit(send_tasks)

            return updated

    @staticmethod
    def get_blocked_hosts(host_ids: list[int], command_type) -> set[int]:
        return set(
            HostCommandBlock.objects.filter(
                host_id__in=host_ids,
                command_type=command_type
            ).values_list('host_id', flat=True)
        )
