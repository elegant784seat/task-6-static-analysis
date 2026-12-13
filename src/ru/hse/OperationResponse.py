import base64
import json
from typing import ClassVar

from javaobj import loads as load_java
from javaobj.v1.beans import JavaObject


class OperationResponse:
    SUCCEED = 0
    ALREADY_LOGGED = 1
    NOT_LOGGED = 2
    NO_USER_INCORRECT_PASSWORD = 3
    INCORRECT_RESPONSE = 4
    UNDEFINED_ERROR = 5
    INCORRECT_SESSION = 6
    NO_MONEY = 7
    ENCODING_ERROR = 8
    ALREADY_INITIATED = 9
    NULL_ARGUMENT = 10
    CONNECTION_ERROR = 11

    NOT_LOGGED_RESPONSE: ClassVar["OperationResponse"]
    INCORRECT_SESSION_RESPONSE: ClassVar["OperationResponse"]
    ALREADY_INITIATED_RESPONSE: ClassVar["OperationResponse"]
    CONNECTION_ERROR_RESPONSE: ClassVar["OperationResponse"]

    def __init__(self, code: int, body: object = None) -> None:
        self.code = code
        self.body = body

    def to_result_string(self) -> str:
        if self.body is None:
            return str(self.code)
        if isinstance(self.body, OperationResponse):
            return f"{self.code}|3|{self.body.to_result_string()}"
        if isinstance(self.body, str):
            return f"{self.code}|1|{self.body}"

        data = json.dumps(self.body, ensure_ascii=False).encode("utf-8")
        payload = base64.b64encode(data).decode("ascii")
        return f"{self.code}|2|json:{payload}"

    @classmethod
    def from_string(cls, string: str) -> "OperationResponse":
        code_text, separator, body_text = string.partition("|")
        try:
            code = int(code_text)
            if separator:
                return cls._parse_body(code, body_text)
            if code >= 0:
                return cls(code)
        except (ValueError, RecursionError):
            pass
        return cls(cls.UNDEFINED_ERROR, body_text if separator else string)

    @classmethod
    def _parse_body(cls, code: int, body_text: str) -> "OperationResponse":
        mode, separator, payload = body_text.partition("|")
        if not separator:
            raise ValueError("Missing response payload separator")
        if mode == "1":
            return cls(code, payload)
        if mode == "2":
            return cls(code, cls._decode_value(payload))
        if mode == "3":
            return cls(code, cls.from_string(payload))
        raise ValueError("Unknown response mode")

    @staticmethod
    def _decode_value(payload: str) -> object:
        if payload.startswith("json:"):
            data = base64.b64decode(payload.removeprefix("json:"), validate=True)
            return json.loads(data)
        try:
            value = load_java(base64.b64decode(payload, validate=True))
        except Exception as exc:
            raise ValueError("Invalid Java response payload") from exc
        if not isinstance(value, JavaObject):
            raise ValueError("Expected a boxed Java value")
        return getattr(value, "value", None)

    @classmethod
    def code_to_error_message(cls, code: int) -> str:
        messages = {
            cls.SUCCEED: "SUCCEED",
            cls.ALREADY_LOGGED: "ALREADY LOGGED OR REGISTERED",
            cls.NOT_LOGGED: "NOT LOGGED",
            cls.NO_USER_INCORRECT_PASSWORD: "INCORRECT PASSWORD OR NO SUCH USER",
            cls.INCORRECT_RESPONSE: "INCORRECT RESPONCE",
            cls.UNDEFINED_ERROR: "UNDEFINED ERROR",
            cls.INCORRECT_SESSION: "INCORRECT SESSION NUMBER",
            cls.NO_MONEY: "NOT ENOUGH MONEYS ON BALANCE",
            cls.ENCODING_ERROR: "ENCODING CANNOT BE MADE",
            cls.ALREADY_INITIATED: "ACCOUNT WAS ALREADY INITIATED",
            cls.NULL_ARGUMENT: "Null argument is prohibited",
            cls.CONNECTION_ERROR: "No connection to server",
        }
        return messages.get(code, f"CODE_{code}")

    def __str__(self) -> str:
        message = self.code_to_error_message(self.code)
        if self.body is not None:
            return f"{message}[{self.body}]"
        return message


OperationResponse.NOT_LOGGED_RESPONSE = OperationResponse(OperationResponse.NOT_LOGGED)
OperationResponse.INCORRECT_SESSION_RESPONSE = OperationResponse(
    OperationResponse.INCORRECT_SESSION
)
OperationResponse.ALREADY_INITIATED_RESPONSE = OperationResponse(
    OperationResponse.ALREADY_INITIATED
)
OperationResponse.CONNECTION_ERROR_RESPONSE = OperationResponse(
    OperationResponse.CONNECTION_ERROR
)
