import sqlite3
from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from equicast.db import Database
from equicast.db import database as module
from equicast.errors import DatabaseError

MIGRATIONS = Path(module.__file__).parent / "migrations"

TABLES = {
    "users",
    "accounts",
    "holdings",
    "import_batches",
    "import_batch_tickers",
    "pies",
    "pie_holdings",
    "isin_overrides",
    "password_history",
    "recovery_answers",
    "app_settings",
    "scope_rules",
    "ticker_mappings",
    "transactions",
    "alembic_version",
}


def _tables(db: Database) -> set[str]:
    return set(inspect(db.engine).get_table_names())


def _version(db: Database) -> str:
    with db.engine.connect() as connection:
        return str(connection.execute(text("SELECT version_num FROM alembic_version")).scalar())


def test_the_migrations_folder_holds_the_versions() -> None:
    names = sorted(p.name for p in (MIGRATIONS / "versions").glob("0*.py"))
    assert names[0].startswith("0001")
    assert len(names) == 21
    assert module.BASELINE == "0001"


def test_a_new_file_gets_every_table(tmp_path: Path) -> None:
    assert _tables(Database(tmp_path / "new.db")) == TABLES


def test_a_new_file_is_at_the_latest_version(database: Database) -> None:
    assert _version(database) == "0021"


def test_the_path_is_kept(tmp_path: Path) -> None:
    path = tmp_path / "x.db"
    assert Database(path).path == path


def test_missing_folders_are_created(tmp_path: Path) -> None:
    path = tmp_path / "a" / "b" / "c.db"
    Database(path)
    assert path.is_file()


def test_the_default_path_is_used_without_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    db = Database()
    assert db.path == tmp_path / "ColdSoft Technologies" / "equiCast" / "equiCast.db"
    assert db.path.is_file()


def test_the_engine_points_at_the_file(database: Database) -> None:
    assert database.engine.url.database == str(database.path)
    assert database.engine.url.get_backend_name() == "sqlite"


def test_opening_an_existing_file_again_changes_nothing(tmp_path: Path) -> None:
    first = Database(tmp_path / "x.db")
    with first.session() as session:
        session.execute(text("INSERT INTO app_settings (key, value) VALUES ('k', 'v')"))
        session.commit()
    second = Database(tmp_path / "x.db")
    assert _version(second) == "0021"
    with second.session() as session:
        assert session.execute(text("SELECT value FROM app_settings")).scalar() == "v"


def test_a_session_does_not_expire_its_objects_on_commit(database: Database) -> None:
    session = database.session()
    assert isinstance(session, Session)
    assert session.expire_on_commit is False
    session.close()


def test_a_session_can_be_used_in_a_with_block(database: Database) -> None:
    with database.session() as session:
        assert session.execute(text("SELECT 1")).scalar() == 1


def test_each_call_gives_a_new_session(database: Database) -> None:
    first, second = database.session(), database.session()
    assert first is not second
    first.close()
    second.close()


def test_the_column_collation_makes_usernames_case_insensitive(database: Database) -> None:
    with database.session() as session:
        session.execute(
            text("INSERT INTO users (username, salt, password_hash) VALUES ('Alice', x'00', x'00')")
        )
        session.commit()
        found = session.execute(
            text("SELECT count(*) FROM users WHERE username = 'ALICE'")
        ).scalar()
    assert found == 1


# --- older files --------------------------------------------------------------------------------


def _upgrade_to(db_path: Path, revision: str) -> None:
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine

    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS))
    engine = create_engine(f"sqlite:///{db_path}")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, revision)
    engine.dispose()


def test_a_file_from_before_alembic_is_stamped_and_brought_up_to_date(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    _upgrade_to(path, "0001")
    raw = sqlite3.connect(path)
    raw.execute("INSERT INTO users (username, salt, password_hash) VALUES ('alice', x'01', x'02')")
    raw.execute("DROP TABLE alembic_version")
    raw.execute("PRAGMA user_version = 4")
    raw.commit()
    raw.close()
    db = Database(path)
    assert _version(db) == "0021"
    assert _tables(db) >= TABLES
    with db.session() as session:
        assert session.execute(text("SELECT username FROM users")).scalar() == "alice"


def test_an_unversioned_older_layout_is_recreated(tmp_path: Path) -> None:
    path = tmp_path / "ancient.db"
    raw = sqlite3.connect(path)
    raw.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
    raw.execute("INSERT INTO users (name) VALUES ('old')")
    raw.execute("PRAGMA user_version = 2")
    raw.commit()
    raw.close()
    db = Database(path)
    assert _version(db) == "0021"
    columns = {c["name"] for c in inspect(db.engine).get_columns("users")}
    assert "username" in columns
    assert "name" not in columns
    with db.session() as session:
        assert session.execute(text("SELECT count(*) FROM users")).scalar() == 0


def test_a_file_with_other_tables_only_is_migrated_without_dropping_them(tmp_path: Path) -> None:
    path = tmp_path / "other.db"
    raw = sqlite3.connect(path)
    raw.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY)")
    raw.commit()
    raw.close()
    assert {"notes"} | TABLES == _tables(Database(path))


# --- failures -----------------------------------------------------------------------------------


def test_a_file_that_cannot_be_opened_raises_a_database_error(tmp_path: Path) -> None:
    folder = tmp_path / "a-folder"
    folder.mkdir()
    with pytest.raises(DatabaseError, match="cannot open the database"):
        Database(folder)


def test_a_file_that_is_not_a_database_raises_a_database_error(tmp_path: Path) -> None:
    path = tmp_path / "junk.db"
    path.write_bytes(b"this is not a sqlite database" * 100)
    with pytest.raises(DatabaseError):
        Database(path)


def test_the_database_error_keeps_the_cause(tmp_path: Path) -> None:
    folder = tmp_path / "a-folder"
    folder.mkdir()
    with pytest.raises(DatabaseError) as caught:
        Database(folder)
    assert caught.value.__cause__ is not None


def test_a_failure_is_logged(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    import logging

    folder = tmp_path / "a-folder"
    folder.mkdir()
    with caplog.at_level(logging.ERROR, logger="equicast.core"), pytest.raises(DatabaseError):
        Database(folder)
    assert "cannot open or migrate the database" in caplog.text


def test_several_threads_may_open_the_same_new_file(tmp_path: Path) -> None:
    import threading

    path = tmp_path / "shared.db"
    errors: list[Exception] = []

    def open_it() -> None:
        try:
            Database(path)
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=open_it) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    assert _version(Database(path)) == "0021"
