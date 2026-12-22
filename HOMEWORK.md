# Создание собственных модулей Ansible

Домашнее задание к [занятию 6 Нетологии](https://github.com/netology-code/mnt-homeworks/tree/MNT-video/08-ansible-06-module). Реализована коллекция `my_own_namespace.yandex_cloud_elk` версии `1.0.0`. Основная часть проверена на localhost, включая установку из архива. Для дополнительной части выполнены локальные тесты с имитацией CLI Yandex Cloud, без создания платных ресурсов.

| Материал | Ссылка |
|---|---|
| Исходный код | [Каталог коллекции](my_own_collection/) · [Документация](my_own_collection/README.md) |
| Версия | [Тег 1.0.0](https://github.com/darthdavvlanas/lighthouse/tree/1.0.0) |
| Установка | [Скачать my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz](https://raw.githubusercontent.com/darthdavvlanas/lighthouse/1.0.0/dist/my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz) · [SHA-256](dist/SHA256SUMS) |
| Подтверждения | [Шаг 4](docs/screenshots/step04.jpg) · [Шаг 6](docs/screenshots/step06.jpg) · [Шаг 15](docs/screenshots/step15.jpg) · [Шаг 16](docs/screenshots/step16.jpg) |

## Подготовка окружения

Вместо отдельного репозитория использована ветка `08-ansible-06-module` публичного проекта `lighthouse`. Коллекция находится в каталоге `my_own_collection`, исходная роль Lighthouse в корне сохранена.

Для разработки использованы Python 3.14.8 и [исходный код Ansible stable-2.20](https://github.com/ansible/ansible/tree/28cefef46c62499ed6fc21693659fe4fabc5e5c6) (`ansible-core 2.20.12.post0`). Команды подготовки из родительского каталога:

```bash
git clone --depth=1 --branch stable-2.20 https://github.com/ansible/ansible.git
cd ansible
python3 -m venv venv
. venv/bin/activate
pip install -r requirements.txt
. hacking/env-setup
ansible --version
deactivate
```

Для повторного входа из каталога `ansible`: `. venv/bin/activate && . hacking/env-setup`. Для использования готового архива клонировать Ansible не требуется, достаточно [установки ansible-core](my_own_collection/README.md#установка-и-быстрый-старт).

## Шаги 1–4. Создание и локальный запуск модуля

[my_own_module.py](my_own_collection/plugins/modules/my_own_module.py) принимает путь `path` и текст `content`. Если файл отсутствует или отличается, модуль пишет данные во временный файл и заменяет целевой через `atomic_move`. При совпадении содержимого возвращается `changed=false`. Режим `--check` предсказывает изменение без записи.

До переноса в коллекцию модуль лежал в `lab06/library/` рядом с [параметрами](examples/args.json). В итоговом репозитории проверку можно повторить из корня:

```bash
cat examples/args.json
python my_own_collection/plugins/modules/my_own_module.py examples/args.json | python -m json.tool
cat /tmp/lighthouse-direct.txt
```

При первом запуске создан файл размером 37 байт. Вывод `cat` подтверждает, что записан текст из JSON.

![Шаг 4. Аргументы, запуск модуля, changed=true и содержимое файла](docs/screenshots/step04.jpg)

## Шаги 5–7. Плейбук с одной задачей

[Плейбук single.yml](examples/single.yml) вызывает модуль напрямую. На скриншоте это локальный модуль в `library/`. После переноса указываем Ansible его новое местоположение с помощью `-M`:

```bash
ansible-playbook -M ./my_own_collection/plugins/modules examples/single.yml
ansible-playbook -M ./my_own_collection/plugins/modules examples/single.yml
cat /tmp/lighthouse-single.txt
deactivate
```

Первый запуск: `ok=1 changed=1 failed=0`. Второй запуск: `ok=1 changed=0 failed=0`. Содержимое совпадает, повторная запись не нужна.

![Шаг 6. Два последовательных запуска single.yml](docs/screenshots/step06.jpg)

## Шаги 8–12. Коллекция и роль

Каркас создан командой `ansible-galaxy collection init my_own_namespace.yandex_cloud_elk`. Корень полученной коллекции перенесён в `my_own_collection`. Имя и версия определены в [galaxy.yml](my_own_collection/galaxy.yml).

| Компонент | Реализация |
|---|---|
| Модуль | [plugins/modules/my_own_module.py](my_own_collection/plugins/modules/my_own_module.py) с разделами DOCUMENTATION, EXAMPLES и RETURN |
| Одна задача роли | [roles/my_own_role/tasks/main.yml](my_own_collection/roles/my_own_role/tasks/main.yml) вызывает модуль по полному имени |
| Значения по умолчанию | [roles/my_own_role/defaults/main.yml](my_own_collection/roles/my_own_role/defaults/main.yml): `my_own_role_path` и `my_own_role_content` |
| Прямой вызов | [playbooks/single.yml](my_own_collection/playbooks/single.yml) использует полное имя модуля |
| Вызов роли | [playbooks/role.yml](my_own_collection/playbooks/role.yml) подключает `my_own_namespace.yandex_cloud_elk.my_own_role` |

## Шаги 13–15. Сборка и установка из локального архива

Команды выполняются из корня репозитория в оболочке с установленным Ansible. В новый каталог копируются только архив и два плейбука, без исходных `roles/` и `plugins/`. В примере сборка идёт во временный каталог, чтобы не перезаписать опубликованный архив в `dist/`.

```bash
(cd dist && sha256sum -c SHA256SUMS)
build_dir=$(mktemp -d)
check_dir=$(mktemp -d)
(cd my_own_collection && ansible-galaxy collection build --output-path "$build_dir")
cp "$build_dir"/*.tar.gz my_own_collection/playbooks/{single,role}.yml "$check_dir/"
cd "$check_dir"
export ANSIBLE_COLLECTIONS_PATH="$PWD/collections"
ansible-galaxy collection install ./my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz -p ./collections
ansible-galaxy collection list my_own_namespace.yandex_cloud_elk
```

Чтобы проверить именно приложенный архив без пересборки, скопируйте `dist/*.tar.gz` вместо `"$build_dir"/*.tar.gz`. В проверочном каталоге `check06` установлена версия `1.0.0`.

![Шаг 15. Локальная установка архива и версия коллекции](docs/screenshots/step15.jpg)

## Шаги 16–17. Проверка установленной версии

В том же каталоге запущены оба плейбука. Они пишут в разные файлы, чтобы отдельно проверить прямой вызов модуля и вызов через роль.

```bash
ansible-playbook single.yml
ansible-playbook role.yml
cat /tmp/lighthouse-{collection,role}.txt
```

Оба запуска завершились с `changed=1` и `failed=0`. Содержимое каждого файла выведено в терминал.

![Шаг 16. Плейбуки с модулем и ролью из установленного архива](docs/screenshots/step16.jpg)

При повторе обе задачи вернули `changed=0`. Это подтверждает идемпотентность и после установки коллекции.

![Повторная проверка. Оба плейбука без изменений](docs/screenshots/step16-repeat.jpg)

## Дополнительная часть. Yandex Cloud и Observability

[Модуль yc_instance](my_own_collection/plugins/modules/yc_instance.py) работает через `yc` и получает из [YAML](my_own_collection/playbooks/yc.example.yml) параметры ОС, vCPU, памяти, диска и сети. [Плейбук создания ВМ](my_own_collection/playbooks/provision.yml) формирует временный инвентарь через `add_host`. [Полный плейбук](my_own_collection/playbooks/observability.yml) включает создание ВМ, ожидает готовности SSH и настраивает три узла.

| Узел | Роль | Назначение |
|---|---|---|
| `clickhouse-01` | [clickhouse](my_own_collection/roles/clickhouse/) | ClickHouse и база `logs`. До запуска Vector плейбук создаёт таблицу `logs.system_logs` |
| `vector-01` | [vector](my_own_collection/roles/vector/) | Сбор системных журналов и отправка в ClickHouse |
| `lighthouse-01` | [lighthouse](my_own_collection/roles/lighthouse/) | Веб-интерфейс Nginx и проверка чтения таблицы от имени `readonly` |

### Что проверено

Из каталога `my_own_collection` с установленной коллекцией выполнены следующие команды:

```bash
python tests/test_modules.py
bash tests/provision.sh
ansible-playbook -i localhost, playbooks/observability.yml --syntax-check
```

Все пять [тестов](my_own_collection/tests/test_modules.py) прошли. [Сценарий provision.sh](my_own_collection/tests/provision.sh) подставляет [локальный имитатор yc](my_own_collection/tests/fixtures/yc). В режиме планирования он не записал состояние, при создании в тестовом состоянии появилось три машины, при повторном запуске изменений не было. В `PLAY RECAP` счётчик `changed=1` относится к одной задаче с циклом, а не к количеству ВМ.

![Локальные проверки двух модулей и повторное создание тестового инвентаря](docs/screenshots/offline.jpg)

**Граница проверки:** синтаксис полного плейбука проверен, но реальные ВМ не создавались, установка сервисов в Yandex Cloud и доставка логов между облачными узлами не проверялись. Для реального запуска нужны настроенный `yc`, существующая сеть и явное разрешение `-e yc_apply=true`. Порядок запуска и проверки описан в [инструкции к коллекции](my_own_collection/README.md#стенд-yandex-cloud).
