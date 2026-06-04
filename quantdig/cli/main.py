import asyncio
import concurrent.futures
import json
import os
import socket
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from quantdig.backend.llm.client import LLMClient
from quantdig.backend.scrapers import arxiv as arxiv_scraper
from quantdig.backend.scrapers import semantic as semantic_scraper
from quantdig.backend.models.paper import VALID_SOURCES, VALID_PROVIDERS
from quantdig.backend.db import (
    init_db,
    save_paper,
    get_cached_search,
    cache_search,
    get_paper,
    get_connection,
    row_to_paper,
)

load_dotenv()

console = Console()

app = typer.Typer(
    name="quantdig",
    help="QuantDig — AI Research Assistant for Quantitative Trading & Finance",
)


def _version_callback(value: bool):
    if value:
        console.print("QuantDig v0.1.0")
        raise typer.Exit()


@app.callback()
def callback(
    version: bool = typer.Option(
        False, "--version", "-V", callback=_version_callback, is_eager=True,
        help="Show version and exit",
    ),
):
    _run_async(init_db())


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    else:
        with concurrent.futures.ThreadPoolExecutor() as pool:
            return pool.submit(lambda: asyncio.run(coro)).result()


def _validate_provider(provider: str):
    if provider not in VALID_PROVIDERS:
        console.print(
            f"[red]Invalid provider '{provider}'. Choose from: {', '.join(sorted(VALID_PROVIDERS))}[/red]"
        )
        raise typer.Exit(1)


def _check_api_key(provider: str):
    key_map = {
        "openai": "OPENAI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "groq": "GROQ_API_KEY",
    }
    if provider == "ollama":
        return True
    key_var = key_map.get(provider)
    if key_var and not os.getenv(key_var):
        console.print(
            f"[yellow]⚠ No {key_var} found in environment. Set it or use --provider ollama for local LLM.[/yellow]"
        )
        return False
    return True


def _is_port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0


def _clear_cache():
    async def _clear():
        conn = await get_connection()
        await conn.execute("DELETE FROM search_cache")
        await conn.commit()
        await conn.close()
    _run_async(_clear())


def _list_all_papers() -> list:
    async def _list():
        conn = await get_connection()
        cursor = await conn.execute("SELECT * FROM papers ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        await conn.close()
        papers = [row_to_paper(row) for row in rows]
        return papers
    return _run_async(_list())


async def _search_semantic(query: str, max_results: int) -> list:
    try:
        return await semantic_scraper.search_semantic_scholar(query, max_results)
    except Exception:
        return []


@app.command()
def search(
    query: str = typer.Argument(..., help="Search query for quantitative finance papers"),
    max_results: int = typer.Option(10, "--max", "-n", help="Maximum number of results"),
    summarize: bool = typer.Option(False, "--summarize", "-s", help="Generate AI summary for each paper"),
    provider: str = typer.Option("openai", "--provider", "-p", help="LLM provider: openai, anthropic, groq, ollama"),
    source: str = typer.Option(
        "arxiv,semantic_scholar", "--source", "-src",
        help="Paper sources (comma-separated): arxiv, semantic_scholar, ssrn",
    ),
    export: Optional[Path] = typer.Option(
        None, "--export", help="Export results to JSON file",
    ),
):
    """Search quantitative finance papers across ArXiv, Semantic Scholar, and SSRN."""
    _validate_provider(provider)
    if summarize:
        _check_api_key(provider)

    sources = [s.strip() for s in source.split(",")]
    unknown = [s for s in sources if s not in VALID_SOURCES]
    if unknown:
        console.print(
            f"[red]Unknown source(s): {', '.join(unknown)}. Valid: {', '.join(sorted(VALID_SOURCES))}[/red]"
        )
        raise typer.Exit(1)

    cached = _run_async(get_cached_search(query))
    if cached:
        papers = cached
        console.print(f"[green]📚 Found {len(cached)} cached results for:[/green] {query}")
    else:
        papers = []
        seen_ids = set()

        if "arxiv" in sources:
            with Progress(
                SpinnerColumn(), TextColumn("[bold blue]Searching ArXiv..."),
                transient=True,
            ) as progress:
                task = progress.add_task("", total=None)
                try:
                    arxiv_papers = arxiv_scraper.search_arxiv(query, max_results=max_results)
                except Exception as e:
                    console.print(f"[red]ArXiv search failed: {e}[/red]")
                    arxiv_papers = []
                progress.remove_task(task)
            for p in arxiv_papers:
                if p.id not in seen_ids:
                    seen_ids.add(p.id)
                    papers.append(p)
                    _run_async(save_paper(p))

        if "semantic_scholar" in sources:
            with Progress(
                SpinnerColumn(), TextColumn("[bold blue]Searching Semantic Scholar..."),
                transient=True,
            ) as progress:
                task = progress.add_task("", total=None)
                sem_papers = _run_async(_search_semantic(query, max_results))
                progress.remove_task(task)
            for p in sem_papers:
                if p.id not in seen_ids:
                    seen_ids.add(p.id)
                    papers.append(p)
                    _run_async(save_paper(p))

        if "ssrn" in sources:
            with Progress(
                SpinnerColumn(), TextColumn("[bold blue]Searching SSRN..."),
                transient=True,
            ) as progress:
                task = progress.add_task("", total=None)
                try:
                    from quantdig.backend.scrapers import ssrn as ssrn_scraper
                    ssrn_papers = _run_async(ssrn_scraper.search_ssrn(query, max_results))
                except Exception as e:
                    console.print(f"[red]SSRN search failed: {e}[/red]")
                    ssrn_papers = []
                progress.remove_task(task)
            for p in ssrn_papers:
                if p.id not in seen_ids:
                    seen_ids.add(p.id)
                    papers.append(p)
                    _run_async(save_paper(p))

        if papers:
            _run_async(cache_search(query, papers))

    if not papers:
        console.print("[yellow]No papers found. Try a different query.[/yellow]")
        raise typer.Exit()

    if export:
        export_data = [p.model_dump() for p in papers]
        for p in export_data:
            if p.get("published_date"):
                p["published_date"] = str(p["published_date"])
        export.write_text(json.dumps(export_data, indent=2, ensure_ascii=False))
        console.print(f"[green]Exported {len(papers)} results to {export}[/green]")

    table = Table(title=f"Results for: {query}", show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=4)
    table.add_column("Title", style="cyan", no_wrap=False)
    table.add_column("Authors", style="green", no_wrap=False)
    table.add_column("Source", style="yellow", width=16)
    table.add_column("Date", style="dim", width=12)

    for i, paper in enumerate(papers, 1):
        author_names = ", ".join(a.name for a in paper.authors[:3])
        if len(paper.authors) > 3:
            author_names += " et al."
        pub_date = paper.published_date.strftime("%Y-%m-%d") if paper.published_date else "N/A"
        table.add_row(
            str(i),
            paper.title,
            author_names,
            paper.source,
            pub_date,
        )

    console.print(table)

    paper_details = [p for p in papers]
    for i, paper in enumerate(paper_details, 1):
        if paper.abstract:
            abstract_preview = paper.abstract[:200] + "..." if len(paper.abstract) > 200 else paper.abstract
            console.print(f"\n[bold]{i}. {paper.title}[/bold]")
            console.print(f"   [dim]URL:[/dim] {paper.url}")
            console.print(f"   [dim]Abstract:[/dim] {abstract_preview}")

    if summarize:
        for i, paper in enumerate(papers, 1):
            client = LLMClient(provider=provider)
            paper_content = f"Title: {paper.title}\n\nAbstract: {paper.abstract}"
            try:
                summary = _run_async(client.summarize(paper_content, "paper_summary"))
                console.print(f"\n[bold]{i}. 🤖 AI Summary for:[/bold] {paper.title}")
                for line in summary.split("\n"):
                    console.print(f"   {line}")
            except Exception as e:
                console.print(f"   [red]⚠ Summary generation failed: {e}[/red]")


@app.command()
def summarize(
    paper_id: str = typer.Argument(..., help="Paper ID (ArXiv ID or URL)"),
    capability: str = typer.Option(
        "paper_summary", "--capability", "-c",
        help="Summary type: paper_summary, strategy_extraction, backtest_idea, literature_gap",
    ),
    provider: str = typer.Option("openai", "--provider", "-p", help="LLM provider"),
):
    """Generate AI summary for a specific paper."""
    _validate_provider(provider)
    _check_api_key(provider)

    paper = _run_async(get_paper(paper_id))
    if not paper:
        console.print(f"[yellow]Paper not found: {paper_id}[/yellow]")
        console.print("Tip: Search for papers first using 'quantdig search'")
        raise typer.Exit(1)

    client = LLMClient(provider=provider)
    paper_content = f"Title: {paper.title}\n\nAbstract: {paper.abstract}"

    console.print(f"\n[bold]📄 {paper.title}[/bold]")
    console.print(f"{'=' * 60}\n")

    try:
        summary = _run_async(client.summarize(paper_content, capability))
        console.print(summary)
    except Exception as e:
        console.print(f"[red]❌ Summary generation failed: {e}[/red]", err=True)


@app.command()
def web(
    host: str = typer.Option("127.0.0.1", "--host", help="Host to bind to"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind to"),
):
    """Launch the QuantDig API server."""
    if _is_port_in_use(host, port):
        console.print(f"[red]Port {port} is already in use on {host}. Choose another port with --port.[/red]")
        raise typer.Exit(1)

    console.print(f"[bold green]Starting QuantDig API at http://{host}:{port}[/bold green]")
    console.print("Press Ctrl+C to stop")

    import uvicorn
    uvicorn.run("quantdig.backend.main:app", host=host, port=port, reload=False)


@app.command()
def config():
    """Show current QuantDig configuration."""
    table = Table(title="QuantDig Configuration", show_header=True, header_style="bold magenta")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("LLM Provider", os.getenv("LLM_PROVIDER", "openai"))
    table.add_row("OpenAI Model", os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    table.add_row("Anthropic Model", os.getenv("ANTHROPIC_MODEL", "claude-3-haiku-20240307"))
    table.add_row("Groq Model", os.getenv("GROQ_MODEL", "mixtral-8x7b-32768"))
    table.add_row("Ollama Model", os.getenv("OLLAMA_MODEL", "llama3"))
    table.add_row("ArXiv Max Results", os.getenv("ARXIV_MAX_RESULTS", "10"))
    table.add_row("Semantic Scholar Max Results", os.getenv("SEMANTIC_SCHOLAR_MAX_RESULTS", "10"))
    table.add_row("Database", os.getenv("QUANTDIG_DB_PATH", "quantdig.db"))
    table.add_row("CORS Origins", os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"))
    table.add_row("Rate Limit Requests", os.getenv("RATE_LIMIT_REQUESTS", "30"))
    table.add_row("Rate Limit Window (s)", os.getenv("RATE_LIMIT_WINDOW", "60"))
    table.add_row("Log Level", os.getenv("LOG_LEVEL", "INFO"))

    console.print(table)


@app.command(name="clear-cache")
def clear_cache_cmd():
    """Clear the search cache."""
    _clear_cache()
    console.print("[green]✅ Search cache cleared.[/green]")


@app.command(name="list-papers")
def list_papers():
    """List all cached papers."""
    papers = _list_all_papers()
    if not papers:
        console.print("[yellow]No papers in the database. Run 'quantdig search' first.[/yellow]")
        return

    table = Table(title="Cached Papers", show_header=True, header_style="bold magenta")
    table.add_column("ID", style="cyan", no_wrap=False)
    table.add_column("Title", style="bold", no_wrap=False)
    table.add_column("Source", style="yellow", width=16)
    table.add_column("Date", style="dim", width=12)

    for paper in papers:
        pub_date = paper.published_date.strftime("%Y-%m-%d") if paper.published_date else "N/A"
        table.add_row(paper.id, paper.title, paper.source, pub_date)

    console.print(table)


if __name__ == "__main__":
    app()
