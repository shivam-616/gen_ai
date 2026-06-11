import cmd
import shlex
import argparse
from github import Github, GithubException


class MyCLi(cmd.Cmd):
    prompt = ">>> "

    def __init__(self):
        super().__init__()
        # Initializing global state tracking within the class object instance
        self.state = {
            "auth_token": None,
            "debug": False
        }

    def do_exit(self, arg):
        """Exit the application."""
        print("Goodbye!")
        return True

    def do_hello(self, arg):
        """Print hello world."""
        print("hello world")

    def do_set_config(self, arg):
        """
        Configure global application settings.
        Usage: set_config --token <your_token> --debug
        """
        # Define an isolated parser for global flags
        parser = argparse.ArgumentParser(prog="set_config")
        parser.add_argument("--token", "-t", help="Global GitHub Auth Token.")
        parser.add_argument("--debug", action="store_true", help="Enable verbose debug printing.")

        try:
            # Use shlex to safely split terminal strings into arguments
            args = parser.parse_args(shlex.split(arg))
            if args.token:
                self.state["auth_token"] = args.token
                print(f"Token updated successfully.")
            if args.debug:
                self.state["debug"] = True
                print("[DEBUG MODE ENABLED] Initializing root structures...")
        except SystemExit:
            # Prevent argparse from closing your entire app on a typo or help command
            pass

    def do_git(self, arg):
        """
        Process repository logs and display specific issue details.
        Usage: git <repo_url> [--index-number <id>]
        """
        # Define a specialized parser for the git command layout
        parser = argparse.ArgumentParser(prog="git")
        parser.add_argument("repo_url", help="The GitHub repository URL (ending in .git).")
        parser.add_argument("--index-number", "-i", type=int, help="Specific GitHub Issue ID number to filter.")

        try:
            parsed_args = parser.parse_args(shlex.split(arg))
        except SystemExit:
            return  # Prevent argparse from killing the interactive session if input fails

        # Read configs from application state
        auth_token = self.state["auth_token"]
        is_debug = self.state["debug"]

        if is_debug:
            print(f"[DEBUG] Active Token: {bool(auth_token)}")

        # Validation of the repository link format
        if not parsed_args.repo_url.endswith(".git"):
            print("Error: The repository link must end with '.git'")
            return

        try:
            # Extract owner and repo name from the string URL safe structure
            parts = parsed_args.repo_url.split("github.com/")[-1].strip("/").split("/")

            if len(parts) >= 2:
                owner = parts[0]
                repo_name = parts[1].split(".git")[0]
                print(f"Targeting Owner: {owner} | Repo: {repo_name}")
            else:
                print("Error: Could not parse owner and repository strings from link.")
                return

            # Initialize GitHub client cleanly
            git = Github(auth=auth_token) if auth_token else Github()
            repo = git.get_repo(f"{owner}/{repo_name}")

            # Optimized Blending Logic: Direct query for specific issue ID (saves massive network overhead)
            if parsed_args.index_number is not None:
                try:
                    issue = repo.get_issue(number=parsed_args.index_number)
                    if issue.state == "open":
                        print('-----------------------------------------------------------')
                        print(f"Issue : #{issue.number} \t || \t{issue.title}")
                        print(f"Body:\n{issue.body or 'No description provided.'}")
                        print('-----------------------------------------------------------\n')
                    else:
                        print(f"Issue #{parsed_args.index_number} is found but currently closed.")
                except Exception:
                    print(f"Error: Issue #{parsed_args.index_number} does not exist in this repository.")
                return

            # Fallback execution: Loop over all open instances
            open_issues = repo.get_issues(state="open")

            if open_issues.totalCount == 0:
                print("No open issues found.")
                return

            for issue in open_issues:
                self._print_issue_card(issue)

        except GithubException as ge:
            print(f"GitHub API Error: {ge.data.get('message', ge)}")
        except Exception as e:
            print(f"An error occurred: {e}")

    def _print_issue_card(self, issue):
        """Internal helper to output uniform formatting layout."""
        print('-----------------------------------------------------------')
        print(f"Issue : #{issue.number} \t || \t{issue.title}")
        print('-----------------------------------------------------------\n')


if __name__ == "__main__":
    app = MyCLi()
    app.cmdloop()
