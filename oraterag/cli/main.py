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

    summary = IngestionService.run(document_id, run_id, source, content, document_type)

    typer.secho(f"Done: {summary['chunks_stored']} chunks, {summary['entities']} entities, "
                f"{summary['relations']} relations for {document_id}", fg=typer.colors.GREEN)
    if summary["failed_chunks"]:
        typer.secho(f"Extraction failed for chunks: {', '.join(summary['failed_chunks'])}",
                    fg=typer.colors.YELLOW)
    return summary["chunks_stored"]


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


graph_app = typer.Typer(help="Inspect the knowledge graph.", no_args_is_help=True)
app.add_typer(graph_app, name="graph")


def _graph():
    from oraterag.domain.rag.extraction.extraction_handler import get_graph
    return get_graph()


@graph_app.command("stats")
def graph_stats():
    """Show node/edge counts and entity types."""
    stats = _graph().stats()
    typer.echo(f"Graph file: {stats['path']}")
    typer.echo(f"Entities: {stats['nodes']}   Relations: {stats['edges']}")
    for entity_type, count in stats["entity_types"].items():
        typer.echo(f"  {entity_type:<15} {count}")


@graph_app.command("search")
def graph_search(query: str = typer.Argument(..., help="Part of an entity name (case-insensitive).")):
    """Find entities whose name contains QUERY."""
    graph = _graph()
    names = graph.search_nodes(query)
    if not names:
        typer.secho("No matching entities", fg=typer.colors.YELLOW)
        raise typer.Exit(code=1)
    for name in names:
        node = graph.get_node(name)
        typer.echo(f"{name}  [{node.get('entity_type')}]  ({graph.node_degree(name)} relations)")


@graph_app.command("entity")
def graph_entity(name: str = typer.Argument(..., help="Exact entity name.")):
    """Show an entity's description and its relations."""
    from oraterag.domain.rag.extraction.prompts import GRAPH_FIELD_SEP

    graph = _graph()
    node = graph.get_node(name)
    if node is None:
        typer.secho(f"Entity '{name}' not found. Try: graph search \"{name}\"", fg=typer.colors.RED)
        raise typer.Exit(code=1)

    typer.secho(f"{name}  [{node.get('entity_type')}]", bold=True)
    typer.echo(node.get("description", "").replace(GRAPH_FIELD_SEP, "\n"))
    typer.echo(f"Sources: {node.get('source_id', '').replace(GRAPH_FIELD_SEP, ', ')}")

    edges = graph.get_node_edges(name)
    typer.echo(f"\nRelations ({len(edges)}):")
    for u, v, data in edges:
        other = v if u == name else u
        typer.echo(f"  - {other}  [{data.get('keywords')}]  weight={data.get('weight')}")
        typer.echo(f"      {data.get('description', '').replace(GRAPH_FIELD_SEP, ' | ')}")


@graph_app.command("sync-neo4j")
def graph_sync_neo4j():
    """Copy the whole knowledge graph into Neo4j (backfill, or catch up after Neo4j was down)."""
    from oraterag.infra.kg.neo4j_graph import get_neo4j_sync

    try:
        neo4j = get_neo4j_sync()
    except Exception as exc:
        typer.secho(f"Cannot connect to Neo4j: {exc}\nIs it running? docker compose up -d neo4j",
                    fg=typer.colors.RED)
        raise typer.Exit(code=1)
    if neo4j is None:
        typer.secho("NEO4J_URI is not set in .env", fg=typer.colors.RED)
        raise typer.Exit(code=1)

    node_count, edge_count = neo4j.sync_graph(_graph().graph)
    typer.secho(f"Synced {node_count} entities and {edge_count} relations to Neo4j. "
                f"Open http://localhost:7474", fg=typer.colors.GREEN)


@graph_app.command("viz")
def graph_viz(
    output: Path = typer.Option(Path("data/graph.html"), "--output", "-o", help="Where to write the HTML file."),
    entity: Optional[str] = typer.Option(None, "--entity", "-e", help="Only show this entity's neighbourhood."),
    depth: int = typer.Option(2, "--depth", "-d", help="Hops around --entity to include."),
    max_nodes: int = typer.Option(300, "--max-nodes", help="Keep only the best-connected nodes above this size."),
    open_browser: bool = typer.Option(True, "--open/--no-open", help="Open the page in your browser."),
):
    """Write an interactive HTML view of the knowledge graph."""
    import webbrowser
    from oraterag.infra.kg.graph_visualizer import render_graph_html, select_subgraph

    graph = _graph().graph
    if graph.number_of_nodes() == 0:
        typer.secho("The graph is empty. Ingest a document first.", fg=typer.colors.YELLOW)
        raise typer.Exit(code=1)
    try:
        subgraph = select_subgraph(graph, entity, depth, max_nodes)
    except KeyError:
        typer.secho(f"Entity '{entity}' not found. Try: graph search \"{entity}\"", fg=typer.colors.RED)
        raise typer.Exit(code=1)

    path = render_graph_html(subgraph, output, highlight=entity).resolve()
    typer.secho(f"Wrote {path}  ({subgraph.number_of_nodes()} entities, {subgraph.number_of_edges()} relations)",
                fg=typer.colors.GREEN)
    if open_browser:
        webbrowser.open(path.as_uri())


if __name__ == "__main__":
    app()
