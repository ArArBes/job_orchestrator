from django.core.management.base import BaseCommand
from hosts.models import Host


class Command(BaseCommand):
    help = 'Create test hosts'

    def handle(self, *args, **options):
        hosts_data = [
            (1, 'host-01', True, {'role': 'web'}),
            (2, 'host-02', True, {'role': 'db'}),
            (3, 'host-03', True, {'role': 'worker'}),
        ]

        for host_id, hostname, is_active, metadata in hosts_data:
            Host.objects.get_or_create(
                id=host_id,
                defaults={
                    'hostname': hostname,
                    'is_active': is_active,
                    'metadata': metadata
                }
            )