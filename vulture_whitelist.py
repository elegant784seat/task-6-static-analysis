from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.client.ApiClient import ApiClient
from ru.hse.client.Client import Client

# Публичный метод интерфейса и его реализация проверяются системным тестом.
IAuthorizationSource.ping
ApiClient.ping

# Диагностический метод остаётся частью интерфейса Client.
Client.get_account_manager
