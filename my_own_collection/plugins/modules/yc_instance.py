#!/usr/bin/python
# Copyright: (c) 2026, darthdavvlanas
# GNU General Public License v3.0+ (https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import annotations

DOCUMENTATION = r'''
---
module: yc_instance
short_description: Создаёт одну виртуальную машину через Yandex Cloud CLI
version_added: "1.0.0"
description:
  - Создаёт ВМ в заданном каталоге или возвращает существующую ВМ этой коллекции.
  - Не меняет и не удаляет существующие машины. Использует внутренний IPv4 без публичного NAT.
  - При конфликте имени или изменении спецификации завершается ошибкой.
author: darthdavvlanas (@darthdavvlanas)
requirements:
  - Настроенный CLI yc на узле выполнения.
options:
  name:
    description: Имя ВМ.
    type: str
    required: true
  folder_id:
    description: Идентификатор каталога Yandex Cloud.
    type: str
    required: true
  zone:
    description: Зона доступности.
    type: str
    required: true
  subnet_id:
    description: Подсеть в выбранной зоне.
    type: str
    required: true
  ssh_key:
    description: Путь к открытому SSH-ключу для yc-user.
    type: path
    required: true
  image_family:
    description: Семейство образа в каталоге standard-images.
    type: str
    default: ubuntu-2404-lts
  cores:
    description: Количество виртуальных процессоров.
    type: int
    default: 2
  memory_gb:
    description: Оперативная память в ГБ.
    type: int
    default: 4
  disk_gb:
    description: Размер загрузочного диска в ГБ.
    type: int
    default: 20
attributes:
  check_mode:
    support: full
'''

EXAMPLES = r'''
- name: Создать ВМ
  my_own_namespace.yandex_cloud_elk.yc_instance:
    name: vector-01
    folder_id: "{{ yc_folder_id }}"
    subnet_id: "{{ yc_subnet_id }}"
    zone: ru-central1-a
    ssh_key: ~/.ssh/id_ed25519.pub
    cores: 2
    memory_gb: 4
    disk_gb: 20
'''

RETURN = r'''
name:
  description: Имя ВМ.
  returned: success
  type: str
instance_id:
  description: Идентификатор ВМ.
  returned: Когда ВМ существует.
  type: str
private_ip:
  description: Внутренний IPv4 для инвентаря.
  returned: Когда ВМ существует.
  type: str
'''

import hashlib
import ipaddress
import json
import os
import re

from ansible.module_utils.basic import AnsibleModule


def yc(module, operation, *args):
    cmd = [module.get_bin_path('yc', required=True), 'compute', 'instance', operation,
           '--folder-id', module.params['folder_id'], '--format', 'json', *args]
    rc, out, err = module.run_command(cmd, expand_user_and_vars=False)
    if rc:
        module.fail_json(msg='yc compute instance %s: %s' % (operation, err.strip()), rc=rc)
    try:
        return json.loads(out)
    except ValueError:
        module.fail_json(msg='Некорректный JSON от yc: ' + operation)


def main():
    module = AnsibleModule(
        argument_spec=dict(
            name=dict(type='str', required=True),
            folder_id=dict(type='str', required=True),
            zone=dict(type='str', required=True),
            subnet_id=dict(type='str', required=True),
            ssh_key=dict(type='path', required=True),
            image_family=dict(type='str', default='ubuntu-2404-lts'),
            cores=dict(type='int', default=2),
            memory_gb=dict(type='int', default=4),
            disk_gb=dict(type='int', default=20),
        ),
        supports_check_mode=True,
    )
    p = module.params
    for key in ('name', 'folder_id', 'subnet_id', 'zone', 'image_family'):
        if not re.fullmatch(r'[a-z][a-z0-9-]*[a-z0-9]', p[key]):
            module.fail_json(msg='Некорректный параметр: ' + key)
    if min(p['cores'], p['memory_gb'], p['disk_gb']) < 1:
        module.fail_json(msg='Размеры ресурсов должны быть положительными')
    if not p['ssh_key'].endswith('.pub') or not os.path.isfile(p['ssh_key']):
        module.fail_json(msg='Укажите существующий открытый ключ .pub')
    # Compare the requested creation spec, not a moving image ID or local path.
    spec = dict(p)
    try:
        with open(p['ssh_key'], 'rb') as public_key:
            spec['ssh_key'] = hashlib.sha256(public_key.read()).hexdigest()
    except OSError as exc:
        module.fail_json(msg=str(exc))
    digest = hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:32]
    instances = yc(module, 'list')
    if not isinstance(instances, list) or not all(isinstance(vm, dict) and vm.get('name') for vm in instances):
        module.fail_json(msg='Некорректный список ВМ от yc')
    matches = [vm for vm in instances if vm['name'] == p['name']]
    if len(matches) > 1:
        module.fail_json(msg='Имя ВМ неоднозначно')
    if matches:
        vm = matches[0]
        labels = vm.get('labels') or {}
        if labels.get('managed-by') != 'yandex-cloud-elk' or labels.get('spec') != digest:
            module.fail_json(msg='Имя занято либо параметры создания изменились. ВМ не изменена.')
    elif module.check_mode:
        module.exit_json(changed=True, name=p['name'])
    else:
        vm = yc(module, 'create', '--name', p['name'], '--zone', p['zone'],
                '--labels', 'managed-by=yandex-cloud-elk,spec=' + digest,
                '--cores', str(p['cores']), '--memory', str(p['memory_gb']),
                '--network-interface', 'subnet-id=' + p['subnet_id'] + ',ipv4-address=auto',
                '--create-boot-disk', 'image-folder-id=standard-images,image-family=%s,size=%d,auto-delete=true'
                % (p['image_family'], p['disk_gb']), '--ssh-key', p['ssh_key'])
    try:
        nic = vm['network_interfaces'][0]
        address = str(ipaddress.IPv4Address(nic['primary_v4_address']['address']))
        if (not vm['id'] or vm['name'] != p['name'] or vm['status'] != 'RUNNING'
                or nic['subnet_id'] != p['subnet_id'] or vm['zone_id'] != p['zone']
                or int(vm['resources']['cores']) != p['cores']
                or int(vm['resources']['memory']) != p['memory_gb'] * 1024**3):
            raise ValueError
    except (KeyError, TypeError, IndexError, ValueError):
        module.fail_json(msg='Проверьте состояние, сеть и ресурсы ВМ: ' + p['name'], changed=not matches)
    module.exit_json(changed=not matches, name=p['name'], instance_id=vm['id'], private_ip=address)


if __name__ == '__main__':
    main()
