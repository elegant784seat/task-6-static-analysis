from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


def test_nested_response_round_trip():
    original = OperationResponse(
        OperationResponse.INCORRECT_RESPONSE,
        OperationResponse(OperationResponse.SUCCEED, 12.5),
    )
    restored = OperationResponse.from_string(
        OperationException(original).to_result_string()
    )
    assert restored.code == original.code
    assert isinstance(restored.body, OperationResponse)
    assert restored.body.code == OperationResponse.SUCCEED
    assert restored.body.body == 12.5


def test_malformed_response():
    response = OperationResponse.from_string("0|2")
    assert response.code == OperationResponse.UNDEFINED_ERROR
    assert response.body == "2"
