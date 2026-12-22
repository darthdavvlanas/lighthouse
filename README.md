# Lighthouse: собственные модули Ansible

Ветка `08-ansible-06-module` содержит решение задания Нетологии. В [отчёте](HOMEWORK.md) собраны команды, результаты и скриншоты шагов 4, 6, 15 и 16.

[Коллекция 1.0.0](my_own_collection/README.md) · [Архив для установки](dist/my_own_namespace-yandex_cloud_elk-1.0.0.tar.gz) · [Сценарий Yandex Cloud](my_own_collection/playbooks/observability.yml)

## Исходная роль lighthouse

Устанавливает [Lighthouse](https://github.com/VKCOM/lighthouse) (веб-интерфейс для ClickHouse) и настраивает nginx для его раздачи.

Роль выполняет:

1. Установку nginx и развёртывание `nginx.conf` из шаблона (с проверкой `nginx -t`).
2. Скачивание архива Lighthouse (ветка `master`) и распаковку в `lighthouse_inst_dir`.
3. Выдачу прав пользователю nginx; на RedHat с включённым SELinux — контекст `httpd_sys_content_t`.

## Требования

- Ansible >= 2.12
- Debian/Ubuntu или RedHat-семейство (пользователь nginx определяется автоматически: `www-data` / `nginx`)
- Доступ в интернет на целевом хосте (загрузка с github.com и пакетов nginx)
- Права root или `become` (задачи используют `become: true`)

## Переменные

Файл `defaults/main.yml` (можно переопределять):

| Переменная | По умолчанию | Описание |
|---|---|---|
| `lighthouse_inst_dir` | `/var/www/lighthouse` | Каталог установки; nginx раздаёт `<каталог>/lighthouse-master` |
| `lighthouse_url` | `https://github.com/VKCOM/lighthouse/archive/refs/heads/master.tar.gz` | URL архива |
| `lighthouse_archive` | `/tmp/lighthouse.tar.gz` | Куда скачивается архив |

Файл `vars/main.yml` (внутренняя):

| Переменная | Описание |
|---|---|
| `nginx_user` | `www-data` для Debian, иначе `nginx` |

## Зависимости

Нет.

## Пример playbook

```yaml
- hosts: lighthouse
  roles:
    - lighthouse
```

## Структура

```
defaults/main.yml          # переменные по умолчанию
vars/main.yml              # nginx_user
handlers/main.yml          # Restart nginx service
templates/nginx.conf.j2    # конфиг nginx (порт 80)
tasks/main.yml             # порядок: nginx -> lighthouse -> права
tasks/install_nginx.yml
tasks/install_lighthouse.yml
tasks/nginx_permissions.yml
tests/                     # inventory и тестовый playbook
```

## Проверка

```bash
ansible-playbook -i tests/inventory tests/test.yml --syntax-check
ansible-lint .
```

## Лицензия

MIT

## Автор

Guskov Kirill
