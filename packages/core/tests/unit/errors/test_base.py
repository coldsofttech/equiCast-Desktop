import pytest

from equicast import errors
from equicast.errors import (
    AlreadyExistsError,
    AuthenticationError,
    DatabaseError,
    EquiCastError,
    NotFoundError,
    ValidationError,
)

BASES = [
    EquiCastError,
    ValidationError,
    NotFoundError,
    AlreadyExistsError,
    AuthenticationError,
    DatabaseError,
]


def test_every_library_error_is_an_equicast_error() -> None:
    assert issubclass(EquiCastError, Exception)
    for error in BASES[1:]:
        assert issubclass(error, EquiCastError)


def test_the_base_is_not_a_value_error() -> None:
    assert not issubclass(EquiCastError, ValueError)


def test_a_validation_error_is_also_a_value_error() -> None:
    assert issubclass(ValidationError, ValueError)
    with pytest.raises(ValueError, match="bad"):
        raise ValidationError("bad")


@pytest.mark.parametrize("error", BASES[2:])
def test_the_other_kinds_are_not_value_errors(error: type[Exception]) -> None:
    assert not issubclass(error, ValueError)


def test_the_kinds_are_separate_from_each_other() -> None:
    kinds = [ValidationError, NotFoundError, AlreadyExistsError, AuthenticationError, DatabaseError]
    for first in kinds:
        for second in kinds:
            assert issubclass(first, second) is (first is second)


@pytest.mark.parametrize("error", BASES)
def test_the_message_is_kept(error: type[Exception]) -> None:
    assert str(error("something went wrong")) == "something went wrong"
    assert error("x").args == ("x",)


@pytest.mark.parametrize("error", BASES)
def test_an_error_can_be_raised_without_a_message(error: type[Exception]) -> None:
    with pytest.raises(error):
        raise error


@pytest.mark.parametrize("error", BASES)
def test_every_error_is_documented(error: type[Exception]) -> None:
    assert error.__doc__


def test_one_handler_catches_every_library_error() -> None:
    caught = []
    for error in BASES[1:]:
        try:
            raise error("x")
        except EquiCastError as exc:
            caught.append(type(exc))
    assert caught == BASES[1:]


def test_the_cause_is_kept_when_chained() -> None:
    cause = OSError("disk")

    def fail() -> None:
        try:
            raise cause
        except OSError as exc:
            raise DatabaseError("cannot open") from exc

    with pytest.raises(DatabaseError) as caught:
        fail()
    assert caught.value.__cause__ is cause


def test_the_package_exports_exactly_the_errors() -> None:
    assert sorted(errors.__all__) == [
        "AccountExistsError",
        "AlreadyExistsError",
        "AuthenticationError",
        "DatabaseError",
        "DuplicateImportError",
        "EquiCastError",
        "HoldingExistsError",
        "InvalidCredentialsError",
        "NotFoundError",
        "PieExistsError",
        "PieHoldingInUseError",
        "PieNotEmptyError",
        "RecoveryNotSetError",
        "TooManyAttemptsError",
        "UnknownAccountError",
        "UnknownHoldingError",
        "UnknownImportError",
        "UnknownPieError",
        "UnknownTickerMappingError",
        "UnknownUserError",
        "UserExistsError",
        "ValidationError",
    ]
    assert all(hasattr(errors, name) for name in errors.__all__)
