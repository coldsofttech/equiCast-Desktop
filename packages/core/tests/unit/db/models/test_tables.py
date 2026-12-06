import pytest
from sqlalchemy import inspect
from sqlalchemy.orm import DeclarativeBase

from equicast.db import Database, models
from equicast.db.models import (
    AccountTable,
    AppSettingTable,
    Base,
    HoldingTable,
    ImportBatchTable,
    ImportBatchTickerTable,
    IsinOverrideTable,
    PasswordHistoryTable,
    PieHoldingTable,
    PieTable,
    RecoveryAnswerTable,
    ScopeRuleTable,
    TickerMappingTable,
    TransactionTable,
    UserTable,
)

TABLES = {
    "accounts": AccountTable,
    "app_settings": AppSettingTable,
    "holdings": HoldingTable,
    "import_batches": ImportBatchTable,
    "import_batch_tickers": ImportBatchTickerTable,
    "isin_overrides": IsinOverrideTable,
    "password_history": PasswordHistoryTable,
    "pie_holdings": PieHoldingTable,
    "pies": PieTable,
    "recovery_answers": RecoveryAnswerTable,
    "scope_rules": ScopeRuleTable,
    "ticker_mappings": TickerMappingTable,
    "transactions": TransactionTable,
    "users": UserTable,
}


def columns(table: type[Base]) -> dict[str, object]:
    return {column.name: column for column in table.__table__.columns}


def test_the_base_is_a_declarative_base() -> None:
    assert issubclass(Base, DeclarativeBase)
    assert Base.__doc__


def test_the_package_exports_every_table() -> None:
    assert sorted(models.__all__) == sorted([*(t.__name__ for t in TABLES.values()), "Base"])
    assert all(hasattr(models, name) for name in models.__all__)


@pytest.mark.parametrize(("name", "table"), TABLES.items())
def test_every_table_has_its_name_and_documentation(name: str, table: type[Base]) -> None:
    assert table.__tablename__ == name
    assert issubclass(table, Base)
    assert table.__doc__


def test_the_metadata_knows_exactly_these_tables() -> None:
    assert set(Base.metadata.tables) == set(TABLES)


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        (AccountTable, ["id", "user_id", "name", "account_type", "description", "vendor", "icon"]),
        (AppSettingTable, ["key", "value"]),
        (
            HoldingTable,
            [
                "id",
                "account_id",
                "ticker",
                "name",
                "exchange",
                "instrument_type",
                "website",
                "quantity",
                "average_price",
                "currency",
            ],
        ),
        (
            ImportBatchTable,
            ["id", "user_id", "account_id", "source", "file_hash", "row_count", "created_at"],
        ),
        (IsinOverrideTable, ["id", "user_id", "ticker", "exchange", "isin"]),
        (PasswordHistoryTable, ["id", "user_id", "salt", "password_hash"]),
        (PieTable, ["id", "account_id", "name", "description", "icon"]),
        (
            RecoveryAnswerTable,
            ["id", "user_id", "question_set", "question", "salt", "answer_hash"],
        ),
        (ScopeRuleTable, ["id", "user_id", "field", "values"]),
        (
            UserTable,
            [
                "id",
                "username",
                "salt",
                "password_hash",
                "first_name",
                "last_name",
                "picture",
                "picture_type",
                "currency",
                "transaction_type",
                "tax_residency",
                "income_tax_band",
                "news_days",
                "live_refresh_minutes",
                "default_period",
                "market_provider",
                "guid",
                "scope_saved",
                "scope_everything",
                "scope_limit",
                "scope_growth_years",
                "screener_show_all",
            ],
        ),
    ],
)
def test_the_columns(table: type[Base], expected: list[str]) -> None:
    assert list(columns(table)) == expected


@pytest.mark.parametrize(
    ("table", "nullable"),
    [
        (AccountTable, {"icon"}),
        (PieTable, {"icon"}),
        (UserTable, {"picture", "picture_type", "scope_limit"}),
        (AppSettingTable, set()),
        (HoldingTable, set()),
        (ImportBatchTable, set()),
        (IsinOverrideTable, set()),
        (PasswordHistoryTable, set()),
        (RecoveryAnswerTable, set()),
        (ScopeRuleTable, set()),
    ],
)
def test_only_these_columns_may_be_null(table: type[Base], nullable: set[str]) -> None:
    actual = {name for name, column in columns(table).items() if column.nullable}  # type: ignore[attr-defined]
    assert actual == nullable


@pytest.mark.parametrize(
    "table",
    [
        AccountTable,
        HoldingTable,
        ImportBatchTable,
        IsinOverrideTable,
        PasswordHistoryTable,
        PieHoldingTable,
        PieTable,
        RecoveryAnswerTable,
        ScopeRuleTable,
        UserTable,
    ],
)
def test_ids_are_never_reused(table: type[Base]) -> None:
    assert table.__table__.dialect_options["sqlite"]["autoincrement"] is True  # type: ignore[attr-defined]


def test_the_key_of_the_app_settings_is_its_primary_key() -> None:
    primary_key = AppSettingTable.__table__.primary_key
    assert [c.name for c in primary_key.columns] == ["key"]  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("table", "unique"),
    [
        (AccountTable, ["user_id", "name"]),
        (HoldingTable, ["account_id", "ticker"]),
        (ImportBatchTable, ["account_id", "source", "file_hash"]),
        (IsinOverrideTable, ["user_id", "ticker", "exchange"]),
        (PieTable, ["account_id", "name"]),
    ],
)
def test_the_unique_constraints(table: type[Base], unique: list[str]) -> None:
    from sqlalchemy import UniqueConstraint

    constraints = [
        [c.name for c in constraint.columns]
        for constraint in table.__table__.constraints  # type: ignore[attr-defined]
        if isinstance(constraint, UniqueConstraint)
    ]
    assert unique in constraints


def test_the_username_is_unique_and_case_insensitive() -> None:
    username = columns(UserTable)["username"]
    assert username.unique is True  # type: ignore[attr-defined]
    assert username.type.collation == "NOCASE"  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    ("table", "names"),
    [
        (AccountTable, ["name"]),
        (PieTable, ["name"]),
        (HoldingTable, ["ticker"]),
        (IsinOverrideTable, ["ticker", "exchange"]),
    ],
)
def test_names_compare_without_regard_to_case(table: type[Base], names: list[str]) -> None:
    for name in names:
        assert columns(table)[name].type.collation == "NOCASE"  # type: ignore[attr-defined]


def test_the_defaults_of_a_user_match_the_server_defaults() -> None:
    defaults = {
        "currency": "GBP",
        "transaction_type": "average_cost",
        "tax_residency": "UK",
        "income_tax_band": "basic",
        "news_days": 30,
        "live_refresh_minutes": 5,
        "default_period": "MAX",
        "market_provider": "yahoo_finance",
        "first_name": "",
        "last_name": "",
    }
    for name, value in defaults.items():
        column = columns(UserTable)[name]
        assert column.default.arg == value  # type: ignore[attr-defined]
        assert str(column.server_default.arg) == str(value)  # type: ignore[attr-defined]


def test_the_defaults_of_a_holding() -> None:
    for name in ("name", "exchange", "instrument_type", "website"):
        assert columns(HoldingTable)[name].default.arg == ""  # type: ignore[attr-defined]
    for name in ("quantity", "average_price"):
        assert columns(HoldingTable)[name].default.arg == 0.0  # type: ignore[attr-defined]


def test_the_defaults_of_an_account_and_a_pie() -> None:
    for table in (AccountTable, PieTable):
        assert columns(table)["description"].default.arg == ""  # type: ignore[attr-defined]
    assert columns(AccountTable)["vendor"].default.arg == ""  # type: ignore[attr-defined]
    assert columns(IsinOverrideTable)["exchange"].default.arg == ""  # type: ignore[attr-defined]


def test_binary_columns_are_large_binary() -> None:
    from sqlalchemy import LargeBinary

    for table, names in (
        (UserTable, ["salt", "password_hash", "picture"]),
        (PasswordHistoryTable, ["salt", "password_hash"]),
        (RecoveryAnswerTable, ["salt", "answer_hash"]),
    ):
        for name in names:
            assert isinstance(columns(table)[name].type, LargeBinary)  # type: ignore[attr-defined]


def test_the_migrated_database_has_the_declared_tables_and_columns(database: Database) -> None:
    found = inspect(database.engine)
    for name, table in TABLES.items():
        assert {c["name"] for c in found.get_columns(name)} == set(columns(table)), name


def test_a_row_can_be_stored_and_read_back(database: Database) -> None:
    with database.session() as session:
        session.add(UserTable(username="alice", salt=b"s", password_hash=b"h"))
        session.commit()
        user = session.query(UserTable).one()
        assert (user.currency, user.news_days, user.market_provider) == ("GBP", 30, "yahoo_finance")
        assert user.picture is None
