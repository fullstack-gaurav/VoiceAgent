"""OrateRAG command line.

    python -m oraterag.cli ingest text "Refunds take 5 days." --name refund-policy
    python -m oraterag.cli ingest file data/inputs/policy.md
    python -m oraterag.cli ingest folder data/inputs --pattern "*.md"
"""
from pathlib import Path
from typing import Optional

import typer

from oraterag.service.ingestion import IngestionService
from oraterag.utils import create_id

app = typer.Typer(help="OrateRAG command line.", no_args_is_help=True)
ingest_app = typer.Typer(help="Ingest documents into the RAG pipeline.", no_args_is_help=True)
app.add_typer(ingest_app, name="ingest")

TEXT_EXTENSIONS = {".txt", ".md", ".markdown"}


def _ingest(content: str, source: str, document_type: str, document_id: Optional[str]) -> int:
    document_id = document_id or create_id("document")
    run_id = create_id("runid")
    typer.echo(f"Ingesting {source}  (document_id={document_id}, run_id={run_id})")

    stored = IngestionService.run(document_id, run_id, source, content, document_type)

    typer.secho(f"Done: {stored} chunks stored for {document_id}", fg=typer.colors.GREEN)
    return stored


def _read_text_file(path: Path) -> str:
    if path.suffix.lower() not in TEXT_EXTENSIONS:
        raise typer.BadParameter(
            f"{path.name}: only {', '.join(sorted(TEXT_EXTENSIONS))} files are supported for now"
        )
    return path.read_text(encoding="utf-8")


@ingest_app.command("text")
def ingest_text(
    content: str = typer.Argument(..., help="Text to ingest."),
    name: str = typer.Option("cli-text", "--name", "-n", help="Source name stored as the file path."),
    document_id: Optional[str] = typer.Option(None, "--document-id", help="Reuse an id to overwrite an existing document."),
):
    """Ingest a piece of text."""
    _ingest(content, name, "text", document_id)


@ingest_app.command("file")
def ingest_file(
    path: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True, help="A .txt or .md file."),
    document_id: Optional[str] = typer.Option(None, "--document-id", help="Reuse an id to overwrite an existing document."),
):
    """Ingest a single text or markdown file."""
    _ingest(_read_text_file(path), str(path), path.suffix, document_id)


@ingest_app.command("folder")
def ingest_folder(
    folder: Path = typer.Argument(..., exists=True, file_okay=False, help="Folder to scan."),
    pattern: str = typer.Option("*", "--pattern", "-p", help='Glob pattern, e.g. "*.md".'),
    recursive: bool = typer.Option(False, "--recursive", "-r", help="Include subfolders."),
):
    """Ingest every supported file in a folder."""
    candidates = folder.rglob(pattern) if recursive else folder.glob(pattern)
    files = sorted(p for p in candidates if p.is_file() and p.suffix.lower() in TEXT_EXTENSIONS)
    if not files:
        typer.secho(f"No .txt/.md files matching '{pattern}' in {folder}", fg=typer.colors.YELLOW)
        raise typer.Exit(code=1)

    total, failed = 0, []
    for path in files:
        try:
            total += _ingest(_read_text_file(path), str(path), path.suffix, None)
        except Exception as exc:
            failed.append(path)
            typer.secho(f"Failed {path}: {exc}", fg=typer.colors.RED, err=True)

    typer.echo(f"\n{len(files) - len(failed)}/{len(files)} files ingested, {total} chunks stored")
    if failed:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
