from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


class Client:
    _COMMON_ERRORS = frozenset(
        {
            OperationResponse.NULL_ARGUMENT,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.CONNECTION_ERROR,
        }
    )

    def __init__(
        self,
        auth_source: str | IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if isinstance(auth_source, str):
            if data_source is not None:
                raise TypeError("Pass either a server URL or two data sources")
            api_client = ApiClient(auth_source)
            self.account_manager = AccountManager(api_client, api_client)
        else:
            self.account_manager = AccountManager(auth_source, data_source)

    def get_account_manager(self) -> AccountManager:
        return self.account_manager

    def register(self, login: str | None, password: str | None) -> Account | None:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.register(login, password)
        if account is None:
            self._handle_exceptions(
                size, self._COMMON_ERRORS | {OperationResponse.ALREADY_INITIATED}
            )
        return account

    def login(self, login: str | None, password: str | None) -> Account | None:
        size = len(self.account_manager.get_exceptions())
        account = self.account_manager.login(login, password)
        if account is None:
            self._handle_exceptions(
                size,
                self._COMMON_ERRORS
                | {
                    OperationResponse.ALREADY_LOGGED,
                    OperationResponse.NO_USER_INCORRECT_PASSWORD,
                },
            )
        return account

    def logout(self, account: Account | None) -> bool:
        size = len(self.account_manager.get_exceptions())
        result = self.account_manager.logout(account)
        if not result:
            self._handle_exceptions(
                size,
                self._COMMON_ERRORS
                | {OperationResponse.NOT_LOGGED, OperationResponse.INCORRECT_SESSION},
            )
        return result

    def _handle_exceptions(self, start: int, raised_codes: frozenset[int]) -> None:
        for error in self.account_manager.get_exceptions()[start:]:
            if error.response.code in raised_codes:
                raise error
            print(error)

    @staticmethod
    def _read_balance(response: OperationResponse) -> float:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, float
        ):
            return response.body
        if response.code == OperationResponse.INCORRECT_RESPONSE:
            print(response)
            return float("nan")
        raise OperationException(response)

    @staticmethod
    def get_balance(account: Account) -> float:
        return Client._read_balance(account.get_balance())

    @staticmethod
    def withdraw(account: Account, amount: float) -> float:
        return Client._read_balance(account.withdraw(amount))

    @staticmethod
    def deposit(account: Account, amount: float) -> float:
        return Client._read_balance(account.deposit(amount))
