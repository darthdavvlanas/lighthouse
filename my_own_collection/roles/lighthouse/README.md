# lighthouse

Адаптация [роли Lighthouse](https://github.com/darthdavvlanas/lighthouse/tree/890bb4de67cc489a5ce49906bb53a4acb55204a8). Устанавливает Nginx и публикует [VKCOM/lighthouse](https://github.com/VKCOM/lighthouse) на порту 80. Требуются sudo, systemd, tar и gzip. [Шаблон](templates/nginx.conf.j2) заменяет основной конфиг с резервной копией и проверкой `nginx -t`.

[Параметры](defaults/main.yml): `lighthouse_inst_dir`, `lighthouse_url` и `lighthouse_archive`. Браузер обращается к ClickHouse напрямую, поэтому для приватной сети используйте два SSH-туннеля из [инструкции](../../README.md).
