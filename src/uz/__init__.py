import click
from pathlib import Path

from uz.recover import recover_sqlite_db, get_last_records


@click.group()
def main() -> None:
    pass


@main.command("recover")
@click.argument(
    "database",
    type=click.Path(
        exists=True,
        file_okay=True,
        dir_okay=False,
        path_type=Path,
    ),
    help="Path leading to a SQLite database file"
)
def recover(database: Path) -> None:
    try:
        recover_sqlite_db(str(database))
    except Warning as error:
        raise click.ClickException(str(error)) from error

    click.echo(f"Recovered database file: {database}")
    print(f"{get_last_records(str(database))}")
