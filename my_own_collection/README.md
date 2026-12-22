# my_own_namespace.yandex_cloud_elk 1.0.0

Коллекция для [задания «Создание собственных модулей»](https://github.com/netology-code/mnt-homeworks/tree/MNT-video/08-ansible-06-module). В первом примере один модуль управляет текстовым файлом. Во втором модуль для Yandex Cloud создаёт три ВМ, а роли разворачивают на них ClickHouse, Vector и Lighthouse. Имя коллекции взято из задания: Elasticsearch, Logstash и Kibana в этот стенд не входят.

## Установка и быстрый старт

Нужен `ansible-core` версии 2.19 или новее. Для воспроизведения проверок рекомендуется 2.20 с поддерживаемой версией Python. Внешние Ansible-коллекции не требуются.

```bash
git clone -b 08-ansible-06-module --single-branch https://github.com/darthdavvlanas/lighthouse.git
cd lighthouse
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'ansible-core>=2.20,<2.21'
export ANSIBLE_COLLECTIONS_PATH="$PWD/collections"
ansible-galaxy collection install ./dist/my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz -p "$ANSIBLE_COLLECTIONS_PATH"
ansible-galaxy collection list my_own_namespace.yandex_cloud_elk
ansible-doc my_own_namespace.yandex_cloud_elk.my_own_module
ansible-doc my_own_namespace.yandex_cloud_elk.yc_instance
cd my_own_collection
```

Следующие команды выполняются из каталога `my_own_collection`. Первые два плейбука работают на `localhost`, не требуют облака и не изменяют службы.

```bash
ansible-playbook playbooks/single.yml
ansible-playbook playbooks/role.yml
ansible-playbook playbooks/role.yml
cat /tmp/lighthouse-role.txt
```

## Файл на управляемом узле

[Модуль my_own_module](plugins/modules/my_own_module.py) принимает обязательные `path` (абсолютный путь) и `content` (строка UTF-8). Содержимое записывается без добавления перевода строки. Если байты совпадают, модуль не перезаписывает файл. В режиме `--check` он только сообщает о необходимости изменения. Поля результата: `changed`, `path` и `size` в байтах.

[Роль my_own_role](roles/my_own_role/tasks/main.yml) состоит из одной задачи. В [defaults](roles/my_own_role/defaults/main.yml) заданы `my_own_role_path` и `my_own_role_content`. Пример для группы `web` в вашем инвентаре:

```yaml
---
- name: Настроить описание стенда
  hosts: web
  roles:
    - role: my_own_namespace.yandex_cloud_elk.my_own_role
      my_own_role_path: /tmp/stand.txt
      my_own_role_content: |
        Стенд мониторинга
        Компоненты: ClickHouse, Vector, Lighthouse
```

Родительский каталог должен существовать, а пользователь Ansible должен иметь право записи в него. Модуль не заменяет каталоги, устройства или символические ссылки. Он не предназначен для управления правами и хранения секретов.

## Стенд Yandex Cloud

[Модуль yc_instance](plugins/modules/yc_instance.py) использует [yc compute instance list](https://yandex.cloud/en/docs/cli/cli-ref/compute/cli-ref/instance/list) и [yc compute instance create](https://yandex.cloud/en/docs/compute/cli-ref/instance/create). Он запускается на контроллере. Ключи и токены API в плейбук не передаются.

| Вход | Назначение |
|---|---|
| `name`, `folder_id` | Имя ВМ и каталог, в котором ищется совпадение |
| `zone`, `subnet_id` | Зона и существующая подсеть в этой зоне |
| `ssh_key` | Путь к открытому ключу `.pub` для пользователя `yc-user` |
| `image_family` | Семейство из `standard-images`, по умолчанию `ubuntu-2404-lts` |
| `cores`, `memory_gb`, `disk_gb` | По умолчанию 2 vCPU, 4 ГБ ОЗУ и 20 ГБ на загрузочном диске |

Модуль возвращает `name`, `instance_id` и `private_ip`. Если ВМ отсутствует, `--check` сообщает `changed=true` без создания и без выдуманного адреса. В обычном режиме модуль помечает ВМ метками `managed-by` и `spec`. При повторном запуске проверяются исходная спецификация, состояние RUNNING, зона, подсеть, CPU и память. Модуль не сверяет содержимое диска и образ после создания, не запускает остановленные ВМ и не изменяет чужие ВМ. Конфликт параметров считается ошибкой. Не запускайте несколько операций создания параллельно для одного имени.

### Требования к инфраструктуре

- **Контроллер:** настроенный CLI `yc` с правами на просмотр и создание ВМ, SSH-ключ для `yc-user` и маршрут в подсеть через VPN, промежуточный узел или контроллер внутри VPC.
- **Подсеть:** приватные адреса, исходящий доступ через NAT к пакетам и архивам, DNS. Публичные IP не назначаются. Группы безопасности и маршруты готовятся заранее.
- **Машины:** пример рассчитан на чистые Ubuntu 24.04 x86_64 с cloud-init, Python 3, systemd и sudo. Для ClickHouse нужна поддержка SSE4.2. Полный сценарий использует APT.
- **Сетевой доступ:** TCP 22 от контроллера к ВМ, 8123 от Vector и Lighthouse к ClickHouse. Не публикуйте 8123 и 9000 в интернете. Nginx заменяет основной конфиг с резервным копированием.

### Запуск

Скопируйте [описание трёх ВМ](playbooks/yc.example.yml) и замените идентификаторы каталога и подсети, зону и путь к открытому ключу. Для каждой группы нужна ровно одна ВМ. Можно изменить ресурсы и переопределить `image_family` для конкретного узла. Для установки сервисов используйте совместимые образы Ubuntu.

```bash
cp playbooks/yc.example.yml ../yc.local.yml
# Отредактируйте ../yc.local.yml, затем проверьте план:
ansible-playbook -i localhost, playbooks/provision.yml -e @../yc.local.yml --check
```

**Следующие команды создают платные ресурсы.** Сначала можно выполнить только [создание машин](playbooks/provision.yml), чтобы проверить адреса и доверенные SSH-ключи хостов. [Полный сценарий](playbooks/observability.yml) сам включает тот же этап, поэтому при повторе использует уже созданные ВМ. Временный инвентарь сохраняется только на время запуска.

```bash
ansible-playbook -i localhost, playbooks/provision.yml -e @../yc.local.yml -e yc_apply=true
ansible-playbook -i localhost, playbooks/observability.yml -e @../yc.local.yml -e yc_apply=true
```

При первом подключении проверьте отпечатки SSH-ключей доверенным способом. Передайте нужный приватный ключ через SSH-агент или `--private-key`. Плейбук не отключает проверку ключей и не удаляет ВМ. После практики проверьте ресурсы в консоли и удалите ненужные тестовые машины и диски вручную. Если запуск прервался, уже созданные ВМ могут продолжать тарифицироваться.

### Что настраивают роли

1. **[clickhouse](roles/clickhouse/README.md):** сервер и клиент, локальные и приватный адреса, пользователи и база `logs`. Затем плейбук создаёт `logs.system_logs` с полями `received_at`, `host`, `file` и `message` до запуска Vector.
2. **[vector](roles/vector/README.md):** Vector 0.63.0 читает локальный syslog и отправляет JSONEachRow на внутренний адрес ClickHouse. Плейбук включает rsyslog и добавляет `vector` в группу `adm`.
3. **[lighthouse](roles/lighthouse/README.md):** Nginx раздаёт статический интерфейс. Плейбук проверяет ответ веб-сервера и чтение таблицы через `readonly`. Пользователь `default` с пустым паролем доступен только локально на сервере БД и с адреса Vector, а `readonly` ограничен адресом Lighthouse. Это учебный вариант для изолированной сети.

Для браузера используйте два локальных проброса через узел Lighthouse. Замените значения переменных на внутренние адреса из вывода `provision.yml`.

```bash
ssh -N -L 127.0.0.1:8080:127.0.0.1:80 -L "127.0.0.1:18123:${CH_IP}:8123" "yc-user@${LIGHTHOUSE_IP}"
```

Откройте `http://127.0.0.1:8080/`, укажите сервер `http://127.0.0.1:18123/` и пользователя `readonly` с пустым паролем. На узле Vector выполните `logger -t lighthouse "netology-delivery-test"`. После доставки выполните запрос:

```sql
SELECT received_at, host, file, message
FROM logs.system_logs
WHERE message LIKE '%netology-delivery-test%'
ORDER BY received_at DESC LIMIT 5;
```

## Сборка и локальные проверки

В исходном репозитории есть [тесты модулей](tests/test_modules.py) и [сценарий проверки инвентаря](tests/provision.sh). Подмена `yc` действует только в тестах и не входит в архив. Проверка облачного сценария на имитаторе не подтверждает развёртывание в реальной VPC.

```bash
python tests/test_modules.py
bash tests/provision.sh
ansible-playbook -i localhost, playbooks/observability.yml --syntax-check
ansible-galaxy collection build --output-path /tmp
```

При `--syntax-check` группы серверов ещё не созданы, поэтому возможны предупреждения `Could not match supplied host pattern`. Сопоставление выполняется во время работы `add_host`.

## Происхождение

Новые модули распространяются по [GPL-3.0-or-later](COPYING). Исходные роли адаптированы из [lighthouse](https://github.com/darthdavvlanas/lighthouse/tree/890bb4de67cc489a5ce49906bb53a4acb55204a8), [vector](https://github.com/darthdavvlanas/vector/tree/04b9f7220282809d27d39928e3e953f773337425) и [ansible-clickhouse](https://github.com/darthdavvlanas/ansible-clickhouse/tree/2b69c2e4ce426c8481a3bb31a321e7f1dbb580bc). Автор исходной роли ClickHouse: [Alexey V. Bobrov](https://github.com/AlexeySetevoi/ansible-clickhouse).
