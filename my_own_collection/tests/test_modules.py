"""Offline tests. No cloud account, SSH connection or system-wide changes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ModuleTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name)
        self.env = dict(os.environ, YC_TEST_DIR=temp.name,
                        PATH=str(ROOT / 'tests/fixtures') + os.pathsep + os.environ['PATH'])
        self.path = self.tmp / 'result'
        pub = self.tmp / 'test.pub'
        pub.write_text('offline public key placeholder')
        self.vm = dict(ssh_key=str(pub), name='vector-01', folder_id='testfolder',
                       zone='ru-central1-a', subnet_id='testsubnet')

    def call(self, module, fail=False, **params):
        result = subprocess.run([sys.executable, ROOT / 'plugins/modules' / (module + '.py')],
                                env=self.env, text=True, capture_output=True,
                                input=json.dumps({'ANSIBLE_MODULE_ARGS': params}))
        self.assertEqual(result.returncode, int(fail), result.stdout + result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data.get('failed', False), fail)
        return data

    def write(self, text, **kwargs):
        return self.call('my_own_module', path=str(self.path), content=text, **kwargs)

    def test_text(self):
        self.assertTrue(self.write('Тест', _ansible_check_mode=True)['changed'])
        self.assertFalse(self.path.exists())
        self.assertTrue(self.write('Тест')['changed'])
        inode = self.path.stat().st_ino
        self.assertFalse(self.write('Тест')['changed'])
        self.assertEqual(inode, self.path.stat().st_ino)
        self.assertTrue(self.write('Новый', _ansible_check_mode=True)['changed'])
        self.assertEqual(self.path.read_bytes(), 'Тест'.encode())
        self.assertTrue(self.write('')['changed'])
        self.assertEqual(self.path.read_bytes(), b'')

    def test_bad_paths(self):
        self.path.symlink_to(self.tmp / 'other')
        self.write('bad', fail=True)
        self.assertFalse((self.tmp / 'other').exists())
        self.path = self.tmp / 'missing' / 'log'
        self.write('bad', fail=True)
        self.path = self.tmp
        self.write('bad', fail=True)

    def test_create_then_reuse(self):
        self.assertTrue(self.call('yc_instance', **self.vm, _ansible_check_mode=True)['changed'])
        self.assertFalse((self.tmp / 'vms.json').exists())
        first = self.call('yc_instance', **self.vm)
        self.assertTrue(first['changed'])
        self.assertEqual(first['private_ip'], '10.0.0.10')
        second = self.call('yc_instance', **self.vm)
        self.assertFalse(second['changed'])
        self.assertEqual(first['instance_id'], second['instance_id'])
        self.call('yc_instance', **self.vm, disk_gb=35, fail=True)
        self.assertEqual(len(json.loads((self.tmp / 'vms.json').read_text())), 1)

    def test_cloud_error_does_not_create(self):
        self.env['YC_TEST_ERROR'] = '1'
        self.call('yc_instance', **self.vm, fail=True)
        self.assertFalse((self.tmp / 'vms.json').exists())

    def test_unmanaged_collision(self):
        (self.tmp / 'vms.json').write_text('[{"name": "vector-01"}]')
        self.call('yc_instance', **self.vm, fail=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
