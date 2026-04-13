from django.test import TestCase

from .models import Host, HostCommandBlock
from .services import HostService
from jobs.models import CommandType


class HostModelTest(TestCase):
    def test_create_host(self):
        host = Host.objects.create(id=101, hostname='test-host', is_active=True, metadata={'os': 'linux'})
        self.assertEqual(host.hostname, 'test-host')
        self.assertTrue(host.is_active)

    def test_host_unique_hostname(self):
        Host.objects.create(id=102, hostname='unique')
        with self.assertRaises(Exception):
            Host.objects.create(id=103, hostname='unique')

class HostCommandBlockTest(TestCase):
    def setUp(self):
        self.host = Host.objects.create(id=201, hostname='blocked-host')
        self.cmd = CommandType.objects.create(id=20, name='RESTART', requires_approval=True)

    def test_create_block(self):
        block = HostCommandBlock.objects.create(host=self.host, command_type=self.cmd)
        self.assertEqual(block.host.id, 201)
        self.assertEqual(block.command_type.id, 20)

    def test_unique_together(self):
        HostCommandBlock.objects.create(host=self.host, command_type=self.cmd)
        with self.assertRaises(Exception):
            HostCommandBlock.objects.create(host=self.host, command_type=self.cmd)

class HostServiceTest(TestCase):
    def setUp(self):
        self.host1 = Host.objects.create(id=301, hostname='host1')
        self.host2 = Host.objects.create(id=302, hostname='host2')
        self.cmd = CommandType.objects.create(id=30, name='PING', requires_approval=False)

    def test_get_blocked_hosts(self):
        HostCommandBlock.objects.create(host=self.host1, command_type=self.cmd)
        blocked = HostService.get_blocked_hosts([301, 302], self.cmd)
        self.assertEqual(blocked, {301})

    def test_set_host_command_blocks(self):
        HostService.set_host_command_blocks(301, [self.cmd.id])
        blocks = HostCommandBlock.objects.filter(host_id=301)
        self.assertEqual(blocks.count(), 1)
        self.assertEqual(blocks.first().command_type.id, 30)

        cmd2 = CommandType.objects.create(id=31, name='DEPLOY', requires_approval=True)
        HostService.set_host_command_blocks(301, [cmd2.id])
        blocks = HostCommandBlock.objects.filter(host_id=301)
        self.assertEqual(blocks.count(), 1)
        self.assertEqual(blocks.first().command_type.id, 31)

    def test_delete_host_command_block(self):
        HostCommandBlock.objects.create(host=self.host1, command_type=self.cmd)
        HostService.delete_host_command_block(301, 30)
        self.assertFalse(HostCommandBlock.objects.filter(host_id=301).exists())

