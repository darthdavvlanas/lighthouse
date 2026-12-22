# my_own_role

[Единственная задача](tasks/main.yml) вызывает `my_own_namespace.yandex_cloud_elk.my_own_module`. [Путь и текст](defaults/main.yml) можно заменить через `my_own_role_path` и `my_own_role_content`. При первом запуске [примера](../../playbooks/role.yml) появится `/tmp/lighthouse-role.txt`, при повторном запуске без изменения содержимого файл останется прежним.
