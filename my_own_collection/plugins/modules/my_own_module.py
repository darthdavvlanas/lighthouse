#!/usr/bin/python
# Copyright: (c) 2026, darthdavvlanas
# GNU General Public License v3.0+ (https://www.gnu.org/licenses/gpl-3.0.txt)
from __future__ import annotations

DOCUMENTATION = r'''
---
module: my_own_module
short_description: Создаёт или обновляет текстовый файл
version_added: "1.0.0"
description:
  - Сравнивает содержимое побайтно и атомарно заменяет файл только при отличиях.
  - Родительский каталог должен существовать. Символические ссылки не поддерживаются.
author: darthdavvlanas (@darthdavvlanas)
options:
  path:
    description: Абсолютный путь на управляемом узле.
    type: path
    required: true
  content:
    description: Точный текст в UTF-8, без автоматического добавления перевода строки.
    type: str
    required: true
attributes:
  check_mode:
    support: full
  diff_mode:
    support: none
'''

EXAMPLES = r'''
- name: Записать приветствие
  my_own_namespace.yandex_cloud_elk.my_own_module:
    path: /tmp/lighthouse.txt
    content: "Lighthouse\n"
'''

RETURN = r'''
path:
  description: Путь к файлу на целевом узле.
  type: str
  returned: success
  sample: /tmp/lighthouse.txt
size:
  description: Размер требуемого содержимого в байтах.
  type: int
  returned: success
  sample: 11
'''

import os
import tempfile

from ansible.module_utils.basic import AnsibleModule


def main():
    module = AnsibleModule(
        argument_spec=dict(
            path=dict(type='path', required=True),
            content=dict(type='str', required=True, no_log=True),
        ),
        supports_check_mode=True,
    )
    path = module.params['path']
    data = module.params['content'].encode('utf-8')
    directory = os.path.dirname(path)
    if not os.path.isabs(path) or not os.path.isdir(directory):
        module.fail_json(msg='Укажите абсолютный путь в существующем каталоге', path=path)
    if os.path.islink(path) or (os.path.lexists(path) and not os.path.isfile(path)):
        module.fail_json(msg='Допускается только обычный файл', path=path)

    try:
        changed = True
        if os.path.exists(path):
            with open(path, 'rb') as current:
                changed = current.read(len(data) + 1) != data
        if changed and not module.check_mode:
            with tempfile.NamedTemporaryFile(dir=directory, delete=False) as tmp:
                module.add_cleanup_file(tmp.name)
                tmp.write(data)
            module.atomic_move(tmp.name, path)
    except OSError as exc:
        module.fail_json(msg=str(exc), path=path)
    module.exit_json(changed=changed, path=path, size=len(data))


if __name__ == '__main__':
    main()
