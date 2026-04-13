from django.apps import AppConfig
from django.db import connection


class JobSConfig(AppConfig):
    name = 'jobs'

    def ready(self):
        if connection.introspection.table_names():
            from .models import CommandType
            defaults = [
                (1, 'PING', False),
                (2, 'RESTART_SERVICE', True),
                (3, 'DEPLOY', True),
                (4, 'RUN_SCRIPT', False),
            ]
            for _id, name, requires_approval in defaults:
                CommandType.objects.get_or_create(
                    id=_id,
                    defaults={'name': name, 'requires_approval': requires_approval}
                )
