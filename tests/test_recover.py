import sqlite3

import pytest
from click.testing import CliRunner

from uz import main
from uz.recover import (
    check_database_integrity,
    create_recovery_sql_script,
    recover_db_from_script,
)


@pytest.fixture
def sample_database(tmp_path):
    database = tmp_path / "sample.sqlite"
    with sqlite3.connect(database) as connection:
        connection.execute("""
        CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT);""")
        connection.execute("""
        INSERT INTO items (name) VALUES (?);""", ("test item",))
    return database


def test_temporary_sqlite_database_is_integral(sample_database):
    database = sample_database
    assert database.is_file()
    assert check_database_integrity(database) is True


def test_create_recovery_sql_script_for_temporary_database(
        sample_database,
        tmp_path,
        ):
    database = sample_database
    recovery_script = create_recovery_sql_script(database, tmp_path)

    assert recovery_script == tmp_path / "recovery.sql"
    assert recovery_script.is_file()
    assert recovery_script.stat().st_size > 0


def test_recover_database_from_sql_script(tmp_path):
    recovery_script = tmp_path / "recovery.sql"
    recovery_script.write_text(
        "CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT);\n"
        "INSERT INTO items (name) VALUES ('test item');\n",
        encoding="utf-8",
    )

    recovered_database = recover_db_from_script(recovery_script)

    assert recovered_database.is_file()
    assert check_database_integrity(recovered_database) is True
    with sqlite3.connect(recovered_database) as connection:
        rows = connection.execute("SELECT id, name FROM items;").fetchall()
    assert rows == [(1, "test item")]


def test_recover_command_calls_recovery(sample_database, monkeypatch):
    called_with = None

    def fake_recover(database):
        nonlocal called_with
        called_with = database
        return True

    monkeypatch.setattr("uz.recover_sqlite_db", fake_recover)

    result = CliRunner().invoke(main, ["recover", str(sample_database)])

    assert result.exit_code == 0
    assert called_with == str(sample_database)


def test_recover_command_requires_database_argument():
    result = CliRunner().invoke(main, ["recover"])

    assert result.exit_code != 0