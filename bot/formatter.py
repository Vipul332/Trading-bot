"""
Console presentation layer, built on top of Rich.

Nothing in this module contains business logic -- it only knows how to
render data it is given. This keeps ``cli.py`` and ``orders.py`` free of
any print statements or styling concerns.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from bot.orders import OrderResult
from bot.utils import format_float

console = Console()


def print_banner() -> None:
    """Print the application banner."""
    console.rule("[bold cyan]Trading Bot[/bold cyan]")


def print_request_summary(
    symbol: str, side: str, order_type: str, quantity: float, price: float | None
) -> None:
    """Render a table summarizing the order about to be submitted."""
    table = Table(title="Request Summary", show_header=False, title_style="bold cyan")
    table.add_column("Field", style="bold")
    table.add_column("Value")

    table.add_row("Symbol", symbol)
    table.add_row("Side", side)
    table.add_row("Type", order_type)
    table.add_row("Quantity", format_float(quantity))
    if order_type == "LIMIT":
        table.add_row("Price", format_float(price))

    console.print(table)


@contextmanager
def sending_order_spinner() -> Iterator[None]:
    """Context manager that shows a spinner while the API request is in flight."""
    with console.status("[bold yellow]Sending order...[/bold yellow]", spinner="dots"):
        yield


def print_success(result: OrderResult) -> None:
    """Render a green success panel with the order execution details."""
    table = Table(show_header=False, box=None)
    table.add_column("Field", style="bold green")
    table.add_column("Value")

    table.add_row("Order ID", str(result.order_id))
    table.add_row("Status", str(result.status))
    table.add_row("Executed Qty", str(result.executed_qty))
    table.add_row("Average Price", str(result.avg_price))
    table.add_row("Client Order ID", str(result.client_order_id))
    table.add_row("Timestamp", str(result.timestamp))

    console.print(
        Panel(
            table,
            title="[bold green]Order Placed Successfully[/bold green]",
            border_style="green",
        )
    )


def print_error(
    reason: str, api_error_code: int | None = None, http_status: int | None = None
) -> None:
    """Render a red error panel describing why the order failed."""
    table = Table(show_header=False, box=None)
    table.add_column("Field", style="bold red")
    table.add_column("Value")

    table.add_row("Reason", reason)
    table.add_row("API Error Code", str(api_error_code) if api_error_code is not None else "N/A")
    table.add_row("HTTP Status", str(http_status) if http_status is not None else "N/A")

    console.print(
        Panel(
            table,
            title="[bold red]Failed to Place Order[/bold red]",
            border_style="red",
        )
    )


def print_validation_error(message: str) -> None:
    """Render a validation error message in red."""
    console.print(f"[bold red]Validation Error:[/bold red] {message}")
