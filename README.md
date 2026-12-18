# Ansible role: lighthouse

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
| `lighthouse_inst_dir` | `/var/www/lighthouse` | Каталог установки и root для nginx |
| `lighthouse_url` | `https://github.com/VKCOM/lighthouse/archive/refs/heads/master.tar.gz` | URL архива |
| `lighthouse_archive` | `/tmp/lighthouse.tar.gz` | Куда скачивается архив |
| `lighthouse_nginx_port` | `80` | Порт nginx |
| `lighthouse_server_name` | `_` | `server_name` в nginx |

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
    - role: lighthouse
      vars:
        lighthouse_nginx_port: 8080
```

## Структура

```
defaults/main.yml          # переменные по умолчанию
vars/main.yml              # nginx_user
handlers/main.yml          # Restart nginx service
templates/nginx.conf.j2    # конфиг nginx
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

darthdavvlanas
