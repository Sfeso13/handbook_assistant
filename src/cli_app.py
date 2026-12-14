import argparse
import time

from rich.console import Console
from rich.live import Live
from rich.table import Table
from rich.text import Text

from scripts.answer import generate
from scripts.config import max_memory_tokens, resolve_embed_config, resolve_llm_config
from scripts.decision import route_query
from scripts.memory import update_history
from scripts.retrieval import retrieve, validate_index_config
from chat_retrieve import chat_prompt, retrieve_prompt

HELP_TEXT = """[bold]Commands[/bold]
  /help     Show this help message
  /config   Show the active model configuration
  /clear    Clear the conversation history
  /quit     Exit the assistant
  exit, quit or stop also exit the assistant."""


def debug_print(console, debug, title, content):
    if not debug:
        return

    console.rule(f"[bold red]Debug : {title}")
    console.print(content, markup=False, highlight=False)
    console.rule()


def print_config(console):
    """Validate and print the active configuration. Returns False on error."""
    try:
        llm = resolve_llm_config()
        router = resolve_llm_config("router")
        summary = resolve_llm_config("summary")
        embed = resolve_embed_config()
    except ValueError as exc:
        console.print(f"[bold red]Configuration error:[/bold red] {exc}")
        return False

    table = Table.grid(padding=(0, 2))
    table.add_column(style="bold cyan", no_wrap=True)
    table.add_column()

    table.add_row("Assistant", f"{llm.provider} / {llm.model}")
    table.add_row("Router", f"{router.provider} / {router.model}")
    table.add_row("Summarizer", f"{summary.provider} / {summary.model}")
    table.add_row("Embeddings", f"{embed.provider} / {embed.model}")
    table.add_row("Memory limit", f"{max_memory_tokens()} tokens")

    console.print(table)

    try:
        validate_index_config()
    except RuntimeError as exc:
        console.print(f"[bold yellow]Warning:[/bold yellow] {exc}")

    return True


def print_banner(console):
    console.rule("[bold cyan]handbook_assistant[/bold cyan]")
    if not print_config(console):
        console.print(
            "[dim]Update your .env file (see .env.example) and restart.[/dim]"
        )
        return False
    console.print(HELP_TEXT)
    console.rule()
    return True


def handle_command(console, command, history):
    """Handle slash commands. Returns (handled, history, should_exit)."""
    if command == "/help":
        console.print(HELP_TEXT)
        return True, history, False
    if command == "/config":
        print_config(console)
        return True, history, False
    if command == "/clear":
        history = []
        console.print("[dim]Conversation history cleared.[/dim]")
        return True, history, False
    if command == "/quit":
        return True, history, True
    console.print(f"[yellow]Unknown command:[/yellow] {command}")
    console.print(HELP_TEXT)
    return True, history, False


def main(console, debug=False):
    if not print_banner(console):
        return
    history = []

    while True:
        try:
            user_input = console.input("[bold green]You › [/bold green]").strip()
        except EOFError:
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit", "stop"}:
            break
        if user_input.startswith("/"):
            handled, history, should_exit = handle_command(
                console, user_input.lower(), history
            )
            if should_exit:
                break
            continue

        start = time.time()
        try:
            with console.status("[bold cyan]Deciding..."):
                route = route_query(user_input)

            if route.lower() == "retrieval":
                with console.status("[bold cyan]Retrieving context..."):
                    retrieved_chunks = retrieve(user_input)
                    debug_print(console, debug, "Retrieved chunks", retrieved_chunks)
                    prompt = retrieve_prompt(
                        user_input, history, retrieved_chunks=retrieved_chunks
                    )
                console.print("[bold cyan]Context Retrieved!")
            else:
                prompt = chat_prompt(user_input, history)

            debug_print(console, debug, "Constructed prompt", prompt)

            response_stream = iter(generate(prompt, stream=True))
            with console.status("[bold green]Generating answer..."):
                first_token = next(response_stream, "")
            answer = ""

            # Render the accumulated answer so Rich wraps at word boundaries.
            display = Text()
            display.append("Assistant: ", style="bold green")
            with Live(display, console=console, refresh_per_second=30) as live:
                if first_token:
                    answer += first_token
                    display.append(first_token)
                    live.update(display)
                for token in response_stream:
                    answer += token
                    display.append(token)
                    live.update(display)

            console.print()
            end = time.time()
            console.print(f"[bold cyan]Generated in : {end - start:.2f} seconds[/bold cyan]")
            console.print()

            with console.status("[bold green]Updating conversation history..."):
                history = update_history(history, user_input, answer)

            if debug:
                for msg in history:
                    debug_print(
                        console,
                        debug,
                        "Conversation history",
                        f"{msg['role']} : {msg['content']}",
                    )
        except KeyboardInterrupt:
            console.print("\n[dim]Interrupted.[/dim]")
        except Exception as exc:
            console.print(f"[bold red]Error:[/bold red] {exc}")
            if debug:
                console.print_exception()


def parse_args():
    parser = argparse.ArgumentParser(
        prog="assist-me",
        description="RAG CLI assistant",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug output (prompts, context, history)",
    )
    return parser.parse_args()


if __name__ == "__main__":
    console = Console()
    try:
        args = parse_args()
        main(console, debug=args.debug)
    except KeyboardInterrupt:
        console.print("\n[dim]See ya![/dim]")
