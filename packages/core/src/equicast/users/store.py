"""User accounts kept in a local SQLite database. It never prints or exits."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from equicast.users.mapping import user_from_row
from equicast.users.recovery import RecoveryMixin

if TYPE_CHECKING:
    from equicast_screener import Scope

    from equicast.db import UserRow
    from equicast.models import User

_UNKNOWN_SALT = b"\0" * 16


class UserStore(RecoveryMixin):
    """Register and verify users, creating the database on first use."""

    def __init__(self, path: Path | None = None) -> None:
        from equicast.db import Database, ScopeRepository, UserRepository

        self._database = Database(path)
        self._users = UserRepository(self._database)
        self._scopes = ScopeRepository(self._database)
        self._resets: dict[int, tuple[int, float]] = {}

    @property
    def path(self) -> Path:
        """Location of the database file."""
        return self._database.path

    def guids(self) -> list[str]:
        """Return every user's cache GUID, oldest account first."""
        return self._users.guids()

    def guid(self, user_id: int) -> str | None:
        """Return the GUID that names this user's cache folders, or ``None`` if there is no user."""
        return self._users.guid_of(user_id)

    def currency(self, user_id: int) -> str:
        """Return the user's default currency, or ``GBP`` if there is no such user."""
        row = self._users.find_by_id(user_id)
        return row.currency if row else "GBP"

    def live_refresh_minutes(self, user_id: int) -> int:
        """Return how often the user wants live prices refreshed, or 5 if there is no such user."""
        row = self._users.find_by_id(user_id)
        return row.live_refresh_minutes if row else 5

    def scope(self, user_id: int) -> Scope | None:
        """Return the Screener scope the user saved, or ``None`` if they never chose one."""
        from equicast_screener import Scope, ScopeRule

        row = self._scopes.get(user_id)
        if row is None:
            return None
        rules = tuple(ScopeRule(field, values) for field, values in row.rules)
        return Scope(
            everything=row.everything,
            rules=rules,
            limit=row.limit,
            growth_years=row.growth_years,
        )

    def scope_of_guid(self, guid: str) -> Scope | None:
        """Return the saved Screener scope of the user with this cache GUID, if there is one."""
        user_id = self._users.id_of_guid(guid)
        return None if user_id is None else self.scope(user_id)

    def set_scope(self, user_id: int, scope: Scope) -> None:
        """Save the Screener scope of a user, replacing any earlier one.

        Raises:
            UnknownUserError: If no account has this id.
        """
        from equicast.db import ScopeRow
        from equicast.errors import UnknownUserError

        row = ScopeRow(
            scope.everything,
            scope.limit,
            scope.growth_years,
            tuple((rule.field, tuple(rule.values)) for rule in scope.rules),
        )
        if not self._scopes.set(user_id, row):
            raise UnknownUserError("user not found")

    def has_users(self) -> bool:
        """Return whether any account exists."""
        return self._users.any()

    def usernames(self) -> list[str]:
        """Return every username, oldest account first."""
        return self._users.usernames()

    def profiles(self) -> list[tuple[str, bytes | None, str | None]]:
        """Return each ``(username, picture, picture type)``, oldest account first."""
        return self._users.profiles()

    def register(
        self, username: str, password: str, recovery: list[tuple[int, str]] | None = None
    ) -> User:
        """Create an account, with its security answers when given.

        ``recovery`` holds one ``(question index, answer)`` per question set.

        Raises:
            ValidationError: If the username is empty, the password is too short or the
                security answers are invalid.
            UserExistsError: If the username is already taken.
        """
        from equicast.errors import ValidationError
        from equicast.models import User
        from equicast.security import check_choices, check_password, hash_password, new_salt

        username = username.strip()
        if not username:
            raise ValidationError("username must not be empty")
        check_password(password)
        if recovery is not None:
            check_choices(recovery)
        salt = new_salt()
        user_id = self._users.add(username, salt, hash_password(password, salt))
        if recovery is not None:
            self._store_recovery(user_id, recovery)
        return User(id=user_id, username=username)

    def authenticate(self, username: str, password: str) -> User:
        """Return the user whose credentials match.

        Raises:
            InvalidCredentialsError: If the username is unknown or the password is wrong.
        """
        from equicast.errors import InvalidCredentialsError
        from equicast.security import hash_password, verify_password

        row = self._users.find(username.strip())
        if row is None:
            # Hash anyway so an unknown username takes as long as a wrong password.
            hash_password(password, _UNKNOWN_SALT)
            raise InvalidCredentialsError("invalid username or password")
        if not verify_password(password, row.salt, row.password_hash):
            raise InvalidCredentialsError("invalid username or password")
        return user_from_row(row)

    def update_profile(
        self,
        user_id: int,
        username: str,
        first_name: str,
        last_name: str,
        picture: bytes | None,
        picture_type: str | None,
    ) -> User:
        """Change the names, username and picture of an account.

        Raises:
            ValidationError: If the username is empty, or the picture is too large or not an image.
            UserExistsError: If the username is taken by another account.
            UnknownUserError: If no account has this id.
        """
        from equicast.config import catalog
        from equicast.errors import UnknownUserError, ValidationError

        username = username.strip()
        if not username:
            raise ValidationError("username must not be empty")
        if picture is not None:
            limits = catalog.section("picture", catalog.USERS)
            if picture_type not in limits["types"]:
                raise ValidationError("picture must be a PNG, JPEG or WebP image")
            if len(picture) > limits["max_bytes"]:
                raise ValidationError("picture is too large")
        else:
            picture_type = None
        row = self._users.update_profile(
            user_id, username, first_name.strip(), last_name.strip(), picture, picture_type
        )
        if row is None:
            raise UnknownUserError("user not found")
        return user_from_row(row)

    def change_password(self, user_id: int, current_password: str, new_password: str) -> None:
        """Replace the password of an account after checking the current one.

        Raises:
            UnknownUserError: If no account has this id.
            InvalidCredentialsError: If the current password is wrong.
            ValidationError: If the new password is too short, or is the current password or
                one of the last three it replaced.
        """
        from equicast.errors import InvalidCredentialsError, UnknownUserError
        from equicast.security import verify_password

        row = self._users.find_by_id(user_id)
        if row is None:
            raise UnknownUserError("user not found")
        if not verify_password(current_password, row.salt, row.password_hash):
            raise InvalidCredentialsError("invalid password")
        self._replace_password(row, new_password)

    def _replace_password(self, row: UserRow, new_password: str) -> None:
        from equicast.errors import ValidationError
        from equicast.security import check_password, hash_password, new_salt, verify_password

        check_password(new_password)
        used = [(row.salt, row.password_hash), *self._users.password_history(row.id)]
        if any(verify_password(new_password, salt, hashed) for salt, hashed in used):
            raise ValidationError("new password must differ from your last 3 passwords")
        salt = new_salt()
        self._users.set_password(row.id, salt, hash_password(new_password, salt))

    def delete_account(self, user_id: int, password: str) -> None:
        """Permanently remove an account after checking its password.

        Raises:
            UnknownUserError: If no account has this id.
            InvalidCredentialsError: If the password is wrong.
        """
        from equicast.errors import InvalidCredentialsError, UnknownUserError
        from equicast.security import verify_password

        row = self._users.find_by_id(user_id)
        if row is None:
            raise UnknownUserError("user not found")
        if not verify_password(password, row.salt, row.password_hash):
            raise InvalidCredentialsError("invalid password")
        self._users.delete(user_id)
