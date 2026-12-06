"""User profiles, settings and account deletion, served under ``/api/v1/users``."""

from functools import lru_cache
from typing import TYPE_CHECKING, Annotated, Any

from equicast import SettingsStore, UserStore
from fastapi import APIRouter, Depends, HTTPException, status

from equicast_api.routers.v1.ids import UserId
from equicast_api.schemas.v1 import (
    AccountDelete,
    PasswordChange,
    ProfileUpdate,
    RecoveryStatusResponse,
    RecoveryUpdate,
    SettingsUpdate,
    UserResponse,
)

if TYPE_CHECKING:
    from equicast import User

router = APIRouter(prefix="/users", tags=["users"])

UNAUTHORIZED: dict[int | str, dict[str, Any]] = {
    status.HTTP_401_UNAUTHORIZED: {"description": "Invalid username or password."}
}
REGISTER_ERRORS: dict[int | str, dict[str, Any]] = {
    status.HTTP_409_CONFLICT: {"description": "Username is already taken."},
    status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid username or password."},
}


@lru_cache
def get_user_store() -> UserStore:
    """Return the user store, created once per process in the user's app data folder."""
    return UserStore()


Users = Annotated[UserStore, Depends(get_user_store)]


@lru_cache
def get_settings_store() -> SettingsStore:
    """Return the settings store, created once per process in the user's app data folder."""
    return SettingsStore()


Settings = Annotated[SettingsStore, Depends(get_settings_store)]


def picture_data_url(picture: bytes | None, picture_type: str | None) -> str | None:
    import base64

    if picture is None:
        return None
    return f"data:{picture_type};base64,{base64.b64encode(picture).decode('ascii')}"


def user_response(user: User) -> UserResponse:
    picture = picture_data_url(user.picture, user.picture_type)
    return UserResponse(
        id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        picture=picture,
        currency=user.currency,
        transaction_type=user.transaction_type,
        tax_residency=user.tax_residency,
        income_tax_band=user.income_tax_band,
        news_days=user.news_days,
        market_provider=user.market_provider,
        live_refresh_minutes=user.live_refresh_minutes,
        default_period=user.default_period,
        screener_show_all=user.screener_show_all,
    )


def _decode_picture(data_url: str | None) -> tuple[bytes | None, str | None]:
    import base64
    import binascii

    if data_url is None:
        return None, None
    header, _, payload = data_url.partition(",")
    if not header.startswith("data:") or not header.endswith(";base64"):
        raise ValueError("picture must be a base64 data URL")
    try:
        return base64.b64decode(payload, validate=True), header[5:-7]
    except binascii.Error:
        raise ValueError("picture is not valid base64") from None


@router.put(
    "/{user_id}/profile",
    summary="Update a profile",
    responses={
        **REGISTER_ERRORS,
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
    },
)
def update_profile(user_id: UserId, body: ProfileUpdate, users: Users) -> UserResponse:
    """Change the names, username and picture of an account."""
    from equicast import UnknownUserError, UserExistsError

    try:
        picture, picture_type = _decode_picture(body.picture)
        user = users.update_profile(
            user_id, body.username, body.first_name, body.last_name, picture, picture_type
        )
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except UserExistsError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return user_response(user)


@router.put(
    "/{user_id}/settings",
    summary="Update settings",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": (
                "Unsupported choice, or a new transaction type while an account holds shares."
            )
        },
    },
)
def update_settings(user_id: UserId, body: SettingsUpdate, settings: Settings) -> UserResponse:
    """Change the currency, transaction type and tax details of an account.

    The transaction type cannot change while any of the user's accounts, or a pie in one, holds
    shares.
    """
    from equicast import GeneralSettings, MarketSettings, UnknownUserError

    try:
        user = settings.update(
            user_id,
            GeneralSettings(
                body.currency, body.transaction_type, body.tax_residency, body.income_tax_band
            ),
            MarketSettings(
                body.market_provider,
                body.news_days,
                body.default_period,
                body.live_refresh_minutes,
                body.screener_show_all,
            ),
        )
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    return user_response(user)


@router.put(
    "/{user_id}/password",
    summary="Change the password",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "New password is too short or was used recently."
        },
    },
)
def change_password(user_id: UserId, body: PasswordChange, users: Users) -> None:
    """Replace the password of an account once its current password is confirmed."""
    from equicast import InvalidCredentialsError, UnknownUserError

    try:
        users.change_password(user_id, body.current_password, body.new_password)
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.get(
    "/{user_id}/recovery",
    summary="Get the chosen security questions",
    responses={status.HTTP_404_NOT_FOUND: {"description": "No such user."}},
)
def get_recovery(user_id: UserId, users: Users) -> RecoveryStatusResponse:
    """Return which question the account picked in each set, or none if not set up yet."""
    from equicast import UnknownUserError

    try:
        return RecoveryStatusResponse(questions=users.recovery_choices(user_id))
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.put(
    "/{user_id}/recovery",
    summary="Set the security questions",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid questions or answers."},
    },
)
def set_recovery(user_id: UserId, body: RecoveryUpdate, users: Users) -> None:
    """Set or replace the security answers of an account."""
    from equicast import UnknownUserError

    try:
        users.set_recovery(user_id, [(choice.question, choice.answer) for choice in body.recovery])
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.delete(
    "/{user_id}",
    summary="Delete an account",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        **UNAUTHORIZED,
        status.HTTP_404_NOT_FOUND: {"description": "No such user."},
    },
)
def delete_account(user_id: UserId, body: AccountDelete, users: Users) -> None:
    """Permanently remove an account once its password is confirmed."""
    from equicast import InvalidCredentialsError, UnknownUserError

    from equicast_api.routers.v1.market.common import forget_user

    guid = users.guid(user_id)
    try:
        users.delete_account(user_id, body.password)
    except UnknownUserError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except InvalidCredentialsError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc
    if guid is not None:
        forget_user(guid)
