# vector

Адаптация [роли Vector](https://github.com/darthdavvlanas/vector/tree/04b9f7220282809d27d39928e3e953f773337425). На Linux x86_64 с systemd роль создаёт пользователя и каталоги, устанавливает бинарный файл и проверяет конфигурацию перед применением.

[Параметры](defaults/main.yml): `vector_version`, `vector_extract_dir` и `vector_clickhouse_use_default`. При значении `false` нужен уже созданный в ClickHouse пользователь `vector` и внешний `vector_clickhouse_password`, например из Ansible Vault. По умолчанию используется `default` без пароля. До запуска нужна таблица `logs.system_logs` на первом узле группы `clickhouse`. У пользователя службы должен быть доступ к `/var/log/syslog` или `/var/log/messages`. Пример запуска и выдачи прав: [observability.yml](../../playbooks/observability.yml).
