import typer
from github import Github, GithubException
from typing import Optional

# 1. Initialize the Typer App instance
app = typer.Typer(
    help="Unified GitHub Context CLI tool to process logs and display issue metadata."
)


class AppState:
    """Class to mimic internal class state handling cleanly within Typer."""

    def __init__(self):
        self.auth_token: Optional[str] = None
        self.debug: bool = False


# 2. Main structural Callback engine to capture global application flags
@app.callback()
def main(
        ctx: typer.Context,
        token: Optional[str] = typer.Option(None, "--token", "-t", help="Global GitHub Authentication Token."),
        debug: bool = typer.Option(False, "--debug", help="Enable verbose execution trace logs.")
):
    """
    Configure global parameters before executing nested subcommands.
    """
    # Initialize and persist context state across executions
    state = AppState()
    state.auth_token = token
    state.debug = debug
    ctx.obj = state

    if debug:
        typer.secho(f"[DEBUG MODE ENABLED] Token active status: {bool(token)}", fg=typer.colors.YELLOW)


@app.command()
def git(
        ctx: typer.Context,
        repo_url: str = typer.Argument(..., help="The target GitHub repository URL (must end with .git)."),
        index_number: Optional[int] = typer.Option(None, "--index-number", "-i",
                                                   help="Filter and display details for a specific Issue ID.")
):
    """
    Process repository metadata logs and render matching issue cards.
    """
    # Pull global variables from context state mapping
    state: AppState = ctx.obj

    # Validation check for target string sequence layout
    if not repo_url.endswith(".git"):
        typer.secho("Error: The repository link must end with '.git'", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1)

    try:
        # Extract owner and repository fragments cleanly
        parts = repo_url.split("github.com/")[-1].strip("/").split("/")

        if len(parts) >= 2:
            owner = parts[0]
            repo_name = parts[1].split(".git")[0]
            typer.secho(f"Targeting Owner: {owner} | Repo: {repo_name}", fg=typer.colors.CYAN)
        else:
            typer.secho("Error: Could not parse owner and repository strings from link.", fg=typer.colors.RED, err=True)
            raise typer.Exit(code=1)

        # Initialize API client connection
        git_client = Github(auth=state.auth_token) if state.auth_token else Github()
        repo = git_client.get_repo(f"{owner}/{repo_name}")

        # Isolated tracking branch loop for singular requested target issue matching
        if index_number is not None:
            try:
                issue = repo.get_issue(number=index_number)
                if issue.state == "open":
                    typer.echo("-" * 60)
                    typer.secho(f"Issue : #{issue.number} \t || \t{issue.title}", fg=typer.colors.GREEN)
                    typer.echo(f"Body:\n{issue.body or 'No description provided.'}")
                    typer.echo("-" * 60 + "\n")
                else:
                    typer.echo(f"Issue #{index_number} is found but currently closed.")
            except Exception:
                typer.secho(f"Error: Issue #{index_number} does not exist in this repository.", fg=typer.colors.RED,
                            err=True)
            return

        # Routine fallback collection sequence tracking down all open targets
        open_issues = repo.get_issues(state="open")

        if open_issues.totalCount == 0:
            typer.echo("No open issues found.")
            return

        for issue in open_issues:
            _print_issue_card(issue)

    except GithubException as ge:
        typer.secho(f"GitHub API Error: {ge.data.get('message', ge)}", fg=typer.colors.RED, err=True)
    except Exception as e:
        typer.secho(f"An unexpected failure occurred: {e}", fg=typer.colors.RED, err=True)


def _print_issue_card(issue):
    """Internal helper tracking method to output uniform styling layout blocks."""
    typer.echo("-" * 60)
    typer.secho(f"Issue : #{issue.number} \t || \t{issue.title}", fg=typer.colors.GREEN)
    typer.echo("-" * 60 + "\n")


if __name__ == "__main__":
    app()
