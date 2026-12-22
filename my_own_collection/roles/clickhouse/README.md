# clickhouse

Адаптация [роли Alexey V. Bobrov](https://github.com/AlexeySetevoi/ansible-clickhouse) из [форка с DNF5](https://github.com/darthdavvlanas/ansible-clickhouse/tree/2b69c2e4ce426c8481a3bb31a321e7f1dbb580bc). В этой версии APT использует отдельный файл ключа и signed-by. Роль требует повышения привилегий и systemd.

[Параметры](defaults/main.yml): `clickhouse_version` (по умолчанию `latest`), `clickhouse_listen_host_custom`, `clickhouse_users_default` и `clickhouse_dbs_custom`. Сама роль создаёт базы, но не таблицы. Пример с подготовкой таблицы и сетевыми ограничениями приведён в [плейбуке](../../playbooks/observability.yml). Проверка на сервере: `clickhouse-client --query 'SHOW DATABASES'`.
