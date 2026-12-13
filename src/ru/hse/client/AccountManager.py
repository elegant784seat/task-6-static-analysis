from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    _AUTH_ERRORS = frozenset(
        {
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.ALREADY_LOGGED,
        }
    )
    _LOGOUT_CODES = frozenset(
        {
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        }
    )

    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ) -> None:
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data is not None or self.server_accounts_data is not None:
            raise OperationException(OperationResponse.ALREADY_INITIATED_RESPONSE)
        if not auth_source or not data_source:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            if login in self.active_accounts:
                self._record_code(OperationResponse.ALREADY_INITIATED)
                return None
            response = self.call_register(login, encoded)
            if response.code == OperationResponse.ALREADY_INITIATED:
                response = OperationResponse(
                    OperationResponse.INCORRECT_RESPONSE, response
                )
            return self._store_account(login, response)

    def login(self, login: str | None, password: str | None) -> Account | None:
        encoded = self.get_encoded_password(password)
        if not login or encoded is None:
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is not None:
                self._record_code(
                    OperationResponse.ALREADY_LOGGED, active_account.active_session
                )
                return None
            return self._store_account(login, self.call_login(login, encoded))

    def _store_account(self, login: str, response: OperationResponse) -> Account | None:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, Account
        ):
            self.active_accounts[login] = response.body
            return response.body
        self.register_exception(OperationException(response))
        return None

    def call_register(self, login: str, password: str) -> OperationResponse:
        source = self.server_auth_data
        if source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        response = source.register(login, password)
        errors = self._AUTH_ERRORS | {OperationResponse.ALREADY_INITIATED}
        return self._account_from_response(login, response, errors)

    def call_login(self, login: str, password: str) -> OperationResponse:
        source = self.server_auth_data
        if source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        response = source.login(login, password)
        errors = self._AUTH_ERRORS | {OperationResponse.NO_USER_INCORRECT_PASSWORD}
        return self._account_from_response(login, response, errors)

    def _account_from_response(
        self,
        login: str,
        response: OperationResponse,
        known_errors: frozenset[int],
    ) -> OperationResponse:
        if response.code in known_errors:
            return response
        session = response.body
        if response.code != OperationResponse.SUCCEED or type(session) is not int:
            return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

        account = Account(login)
        account.active_session = session
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    def call_logout(self, account: Account) -> OperationResponse:
        source = self.server_auth_data
        if source is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        session = account.get_active_session()
        if session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE
        response = source.logout(account.get_login(), session)
        if response.code in self._LOGOUT_CODES:
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def logout(self, account: Account | None) -> bool:
        if not account or not account.get_login():
            self._record_code(OperationResponse.NULL_ARGUMENT)
            return False

        login = account.get_login()
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is None:
                self._record_code(OperationResponse.NOT_LOGGED)
                return False
            response = self.call_logout(active_account)
            if response.code != OperationResponse.SUCCEED:
                self.register_exception(OperationException(response))
                return False
            del self.active_accounts[login]
            return True

    def _record_code(self, code: int, body: object = None) -> None:
        self.register_exception(OperationException(OperationResponse(code, body)))

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
