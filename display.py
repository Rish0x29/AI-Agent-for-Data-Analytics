import json
import pandas as pd
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich.text import Text
from rich import box

console = Console()


def print_welcome() -> None:
    banner = Text()
    banner.append("AI Agent for Data Analytics\n", style="bold cyan")
    banner.append("Powered by Claude Opus 4.6", style="dim")
    console.print(Panel(banner, border_style="cyan", padding=(1, 4)))
    console.print(
        Panel(
            "[dim]Commands:[/dim]\n"
            "  Type your question or request to analyse data\n"
            "  [bold]exit[/bold] / [bold]quit[/bold] — close the session\n"
            "  [bold]datasets[/bold] — list loaded datasets\n\n"
            "[dim]Example:[/dim] Load examples/sales_data.csv as 'sales' and show top regions by revenue",
            title="[bold]Getting Started[/bold]",
            border_style="dim",
        )
    )


def print_user_message(text: str) -> None:
    console.print(Panel(text, title="[bold green]You[/bold green]", border_style="green"))


def print_thinking(thinking: str) -> None:
    console.print(
        Panel(
            Text(thinking[:2000] + ("..." if len(thinking) > 2000 else ""), style="dim italic"),
            title="[bold cyan]Thinking[/bold cyan]",
            border_style="cyan",
        )
    )


def print_assistant_text(text: str) -> None:
    console.print(
        Panel(
            Markdown(text),
            title="[bold blue]Assistant[/bold blue]",
            border_style="blue",
        )
    )


def print_tool_call(name: str, inputs: dict) -> None:
    table = Table(show_header=True, header_style="bold magenta", box=box.SIMPLE)
    table.add_column("Tool", style="magenta bold")
    table.add_column("Input")
    formatted = json.dumps(inputs, indent=2, default=str)
    table.add_row(name, Syntax(formatted, "json", theme="monokai", word_wrap=True))
    console.print(table)


def print_tool_result(name: str, result: dict) -> None:
    if "error" in result:
        console.print(
            Panel(
                Text(result["error"], style="bold red"),
                title=f"[red]Tool Error: {name}[/red]",
                border_style="red",
            )
        )
    else:
        formatted = json.dumps(result, indent=2, default=str)
        console.print(
            Panel(
                Syntax(formatted, "json", theme="monokai", word_wrap=True),
                title=f"[yellow]Tool Result: {name}[/yellow]",
                border_style="yellow",
            )
        )


def print_error(msg: str) -> None:
    console.print(Panel(Text(msg, style="bold red"), title="[red]Error[/red]", border_style="red"))


def print_datasets(datasets: dict) -> None:
    if not datasets:
        console.print("[dim]No datasets loaded yet.[/dim]")
        return
    table = Table(title="Loaded Datasets", box=box.ROUNDED)
    table.add_column("Name", style="cyan bold")
    table.add_column("Rows", justify="right")
    table.add_column("Columns", justify="right")
    table.add_column("Column Names", style="dim")
    for name, df in datasets.items():
        table.add_row(
            name,
            str(len(df)),
            str(len(df.columns)),
            ", ".join(df.columns[:6]) + ("..." if len(df.columns) > 6 else ""),
        )
    console.print(table)
