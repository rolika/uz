import sqlite3

import pytest

from uz.recover import check_database_integrity, create_recovery_sql_script


@pytest.fixture
def sample_database(tmp_path):
    database = tmp_path / "sample.sqlite"
    with sqlite3.connect(database) as connection:
        connection.execute("""
        CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)""")
        connection.execute("""
        INSERT INTO items (name) VALUES (?)""", ("test item",))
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