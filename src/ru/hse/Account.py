from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.OperationResponse import OperationResponse


class Account:
    _BODYLESS_RESPONSES = {
        OperationResponse.CONNECTION_ERROR: OperationResponse.CONNECTION_ERROR_RESPONSE,
        OperationResponse.NOT_LOGGED: OperationResponse.NOT_LOGGED_RESPONSE,
    }

    def __init__(self, login: str) -> None:
        self.storage: IAccountDataSource | None = None
        self.login = login
        self.active_session: int | None = None

    def get_login(self) -> str:
        return self.login

    def get_active_session(self) -> int | None:
        return self.active_session

    def withdraw(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.withdraw(self.login, self.active_session, amount)
        return self._balance_response(
            response, accepts_no_money=True, accepts_incorrect_session=True
        )

    def deposit(self, amount: float) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.deposit(self.login, self.active_session, amount)
        return self._balance_response(response)

    def get_balance(self) -> OperationResponse:
        if self.storage is None:
            return OperationResponse.CONNECTION_ERROR_RESPONSE
        if self.active_session is None:
            return OperationResponse.NOT_LOGGED_RESPONSE

        response = self.storage.get_balance(self.login, self.active_session)
        return self._balance_response(response, accepts_incorrect_session=True)

    @staticmethod
    def _balance_response(
        response: OperationResponse,
        *,
        accepts_no_money: bool = False,
        accepts_incorrect_session: bool = False,
    ) -> OperationResponse:
        code = response.code
        if code == OperationResponse.UNDEFINED_ERROR:
            return response
        normalised = Account._BODYLESS_RESPONSES.get(code)
        if normalised is not None:
            return normalised
        if accepts_incorrect_session and code == OperationResponse.INCORRECT_SESSION:
            return OperationResponse.INCORRECT_SESSION_RESPONSE

        amount_codes = {OperationResponse.SUCCEED}
        if accepts_no_money:
            amount_codes.add(OperationResponse.NO_MONEY)
        if code in amount_codes and isinstance(response.body, float):
            return OperationResponse(code, response.body)
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def init_data_storage(self, accounts_data: IAccountDataSource | None) -> None:
        self.storage = accounts_data
