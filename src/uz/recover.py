import subprocess
from pathlib import Path
import shutil
import sqlite3
from tempfile import TemporaryDirectory


def recover_sqlite_db(path_to_file: str) -> bool:
    p = Path(path_to_file)
    if not p.exists():
        raise Warning(f"File not found at {str(p)}")
    if not check_database_integrity(p):
        raise Warning(f"Database file at {str(p)} not faulty.")
    with TemporaryDirectory(ignore_cleanup_errors=True) as tf:
        try:
            recovery_script = create_recovery_sql_script(p, Path(tf))
        except Warning as w:
            raise Warning(f"Unable to create recovery script: {str(w)}")
        try:
            recovered_db = recover_db_from_script(recovery_script)
        except Warning as w:
            raise Warning(str(w))
        if not check_database_integrity(recovered_db):
            raise Warning(f"Database file at {str(p)} cannot be recovered.")
        # backup original database file
        try:
             backup_file = p.with_suffix(".bkp")
             shutil.copy2(p, backup_file)
        except Warning as w:
            raise Warning(f"Unable to create backup file:\n{str(w)}")
        # overwrite original database file
        try:
            shutil.copy2(recovered_db, p)
            return True
        except Exception as e:
            backup_file.unlink()  # clean up
            raise Warning(f"Unable to overwrite original:\n{str(e)}")


def check_database_integrity(path_to_file: Path) -> bool:
    try:
        conn = sqlite3.connect(path_to_file)
        cursor = conn.cursor()
        cursor.execute("PRAGMA integrity_check;")
        results = cursor.fetchall()
        conn.close()
        if len(results) == 1 and results[0][0].lower() == "ok":
            return True
        else:
            return False
    except sqlite3.Error as e:
        return False


def create_recovery_sql_script(path_to_file: Path, temp_folder: Path) -> Path:
    try:
        recovery_script = temp_folder / "recovery.sql"
        with open(recovery_script, "w", encoding="utf-8") as rs:
            result = subprocess.run(
                ["sqlite3", path_to_file, ".recover"],
                stdout=rs,
                stderr=subprocess.PIPE,
                text=True,
                timeout=300,
            )
        if result.returncode != 0:
            raise Warning(\
                f"Database file at {str(path_to_file)} is not recoverable.")
        return recovery_script
    except FileNotFoundError:
        raise Warning("The sqlite3 command line tool is missing.")
    except subprocess.TimeoutExpired:
        raise Warning("The recovery exceeded the time limit.")


def recover_db_from_script(recovery_script: Path) -> Path:
    parent = recovery_script.parent
    temp_db = parent / "recover.db"
    try:
        with open(recovery_script, "r", encoding="utf-8") as f:
            script = f.read()
        subprocess.run(
            ["sqlite3", temp_db],
            input=script,
            text=True,
            check=True,
        )
    except subprocess.CalledProcessError as e:
        raise Warning\
            (f"Executing the recovery SQL script was unsuccessful:\n{str(e)}")
    return temp_db


def get_last_records(path_to_file: str) -> dict[str, tuple | None]:
    with sqlite3.connect(path_to_file) as conn:
        tables = conn.execute("""
            SELECT name
            FROM sqlite_schema
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
        """).fetchall()
        records = {}
        for (table_name,) in tables:
            quoted_name = table_name.replace('"', '""')
            try:
                record = conn.execute(
                    f"""
                    SELECT *
                    FROM "{quoted_name}"
                    WHERE rowid = (
                        SELECT MAX(rowid)
                        FROM "{quoted_name}"
                    )
                    """
                ).fetchone()
            except sqlite3.OperationalError:
                record = None
            records[table_name] = record
        return records