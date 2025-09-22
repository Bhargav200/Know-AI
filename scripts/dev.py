#!/usr/bin/env python3
"""
Development utilities for the AI Agent project.

This script provides various utilities for development, testing, and maintenance.
"""
import os
import sys
import subprocess
import argparse
from pathlib import Path
from typing import List, Optional, Dict, Any
import json
import shutil
import webbrowser

# Add the project root to the Python path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Import the application config
from app.config import reload_config, SEARCH_API_PROVIDER, OPENAI_API_KEY

class DevTools:
    """Collection of development tools and utilities."""
    
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.verbose = args.verbose
        self.project_root = PROJECT_ROOT
        self.env_file = self.project_root / ".env"
        self.example_env = self.project_root / ".env.example"
        
    def log(self, message: str, level: str = "info") -> None:
        """Log a message with the specified log level."""
        if self.verbose or level in ("error", "warning"):
            prefix = {
                "info": "[INFO] ",
                "success": "[SUCCESS] ",
                "warning": "[WARNING] ",
                "error": "[ERROR] "
            }.get(level, "")
            print(f"{prefix}{message}")
    
    def run_command(self, command: List[str], cwd: Optional[Path] = None) -> int:
        """Run a shell command and return the exit code."""
        cwd = cwd or self.project_root
        self.log(f"Running: {' '.join(command)}")
        
        try:
            result = subprocess.run(
                command,
                cwd=str(cwd),
                check=False,
                capture_output=not self.verbose,
                text=True
            )
            
            if self.verbose and result.stdout:
                print(result.stdout)
                
            if result.returncode != 0:
                if result.stderr:
                    self.log(result.stderr.strip(), "error")
                return result.returncode
                
            return 0
            
        except Exception as e:
            self.log(f"Error running command: {str(e)}", "error")
            return 1
    
    def check_environment(self) -> bool:
        """Check if the development environment is properly set up."""
        self.log("Checking development environment...")
        
        # Check Python version
        if sys.version_info < (3, 10):
            self.log("Python 3.10 or higher is required", "error")
            return False
        
        # Check .env file
        if not self.env_file.exists():
            self.log("No .env file found. Creating from .env.example...", "warning")
            if self.example_env.exists():
                shutil.copy(self.example_env, self.env_file)
                self.log("Created .env file from .env.example")
            else:
                self.log("No .env.example file found. Please create a .env file manually.", "error")
                return False
        
        # Reload config to check API keys
        reload_config()
        
        # Check required API keys
        if not OPENAI_API_KEY or OPENAI_API_KEY == "your_openai_api_key_here":
            self.log("Warning: OPENAI_API_KEY is not set or is using the default value", "warning")
        
        # Check search provider API key
        if SEARCH_API_PROVIDER == "tavily" and not os.getenv("TAVILY_API_KEY"):
            self.log("Warning: TAVILY_API_KEY is not set", "warning")
        elif SEARCH_API_PROVIDER == "serpapi" and not os.getenv("SERPAPI_API_KEY"):
            self.log("Warning: SERPAPI_API_KEY is not set", "warning")
        elif SEARCH_API_PROVIDER == "brave" and not os.getenv("BRAVE_API_KEY"):
            self.log("Warning: BRAVE_API_KEY is not set", "warning")
        
        self.log("Environment check completed", "success")
        return True
    
    def install_dependencies(self) -> int:
        """Install project dependencies."""
        self.log("Installing dependencies...")
        
        # Check if using poetry
        if (self.project_root / "pyproject.toml").exists():
            return self.run_command(["poetry", "install"])
        
        # Fall back to pip
        return self.run_command(["pip", "install", "-r", "requirements.txt"])
    
    def run_tests(self) -> int:
        """Run the test suite."""
        self.log("Running tests...")
        return self.run_command(["pytest", "tests/", "-v" if self.verbose else ""])
    
    def run_linters(self) -> int:
        """Run code linters."""
        self.log("Running linters...")
        
        # Run black
        self.log("Running black...")
        if self.run_command(["black", "--check", "--diff", "app/", "tests/", "scripts/"] + 
                          ([] if self.verbose else ["--quiet"]) + 
                          ["--config", "pyproject.toml" if (self.project_root / "pyproject.toml").exists() else ""]) != 0:
            self.log("Code formatting issues found. Run 'black app/ tests/ scripts/' to fix.", "warning")
        
        # Run isort
        self.log("Running isort...")
        if self.run_command(["isort", "--check-only", "--diff", "app/", "tests/", "scripts/"] +
                          ([] if self.verbose else ["--quiet"]) +
                          ["--settings-path", "pyproject.toml" if (self.project_root / "pyproject.toml").exists() else ""]) != 0:
            self.log("Import ordering issues found. Run 'isort app/ tests/ scripts/' to fix.", "warning")
        
        # Run flake8
        self.log("Running flake8...")
        if self.run_command(["flake8", "app/", "tests/", "scripts/"]) != 0:
            self.log("Code style issues found. See above for details.", "warning")
        
        # Run mypy
        self.log("Running mypy...")
        if self.run_command(["mypy", "app/", "tests/", "scripts/", "--config-file", "mypy.ini" if (self.project_root / "mypy.ini").exists() else ""]) != 0:
            self.log("Type checking issues found. See above for details.", "warning")
        
        return 0
    
    def format_code(self) -> int:
        """Format the codebase."""
        self.log("Formatting code...")
        
        # Run black
        self.log("Running black...")
        if self.run_command(["black", "app/", "tests/", "scripts/", "--config", 
                           "pyproject.toml" if (self.project_root / "pyproject.toml").exists() else ""]) != 0:
            return 1
        
        # Run isort
        self.log("Running isort...")
        if self.run_command(["isort", "app/", "tests/", "scripts/", "--settings-path", 
                           "pyproject.toml" if (self.project_root / "pyproject.toml").exists() else ""]) != 0:
            return 1
        
        self.log("Code formatting complete", "success")
        return 0
    
    def start_development_server(self) -> int:
        """Start the development server."""
        self.log("Starting development server...")
        return self.run_command(["uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8000"])
    
    def open_api_docs(self) -> None:
        """Open the API documentation in the default web browser."""
        url = "http://localhost:8000/docs"
        self.log(f"Opening API documentation at {url}")
        webbrowser.open(url)
    
    def run(self) -> int:
        """Run the specified command."""
        if not hasattr(self.args, 'command'):
            self.parser.print_help()
            return 1
        
        # Run the specified command
        command = getattr(self, f"cmd_{self.args.command}", None)
        if command and callable(command):
            return command()
        
        self.log(f"Unknown command: {self.args.command}", "error")
        return 1
    
    @classmethod
    def create_parser(cls) -> argparse.ArgumentParser:
        """Create the command-line argument parser."""
        parser = argparse.ArgumentParser(description="AI Agent Development Tools")
        parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")
        
        # Subcommands
        subparsers = parser.add_subparsers(dest="command", help="Command to run")
        
        # Check environment
        check_parser = subparsers.add_parser("check", help="Check the development environment")
        check_parser.set_defaults(func=cls.cmd_check)
        
        # Install dependencies
        install_parser = subparsers.add_parser("install", help="Install project dependencies")
        install_parser.set_defaults(func=cls.cmd_install)
        
        # Run tests
        test_parser = subparsers.add_parser("test", help="Run tests")
        test_parser.set_defaults(func=cls.cmd_test)
        
        # Run linters
        lint_parser = subparsers.add_parser("lint", help="Run code linters")
        lint_parser.set_defaults(func=cls.cmd_lint)
        
        # Format code
        fmt_parser = subparsers.add_parser("format", help="Format the codebase")
        fmt_parser.set_defaults(func=cls.cmd_format)
        
        # Start development server
        dev_parser = subparsers.add_parser("dev", help="Start the development server")
        dev_parser.set_defaults(func=cls.cmd_dev)
        
        # Open API docs
        docs_parser = subparsers.add_parser("docs", help="Open API documentation")
        docs_parser.set_defaults(func=cls.cmd_docs)
        
        return parser
    
    # Command handlers
    def cmd_check(self) -> int:
        """Check the development environment."""
        return 0 if self.check_environment() else 1
    
    def cmd_install(self) -> int:
        """Install project dependencies."""
        return self.install_dependencies()
    
    def cmd_test(self) -> int:
        """Run tests."""
        return self.run_tests()
    
    def cmd_lint(self) -> int:
        """Run linters."""
        return self.run_linters()
    
    def cmd_format(self) -> int:
        """Format code."""
        return self.format_code()
    
    def cmd_dev(self) -> int:
        """Start the development server."""
        return self.start_development_server()
    
    def cmd_docs(self) -> int:
        """Open API documentation."""
        self.open_api_docs()
        return 0


def main() -> int:
    """Main entry point."""
    parser = DevTools.create_parser()
    args = parser.parse_args()
    
    # If no command is provided, show help
    if not hasattr(args, 'func'):
        parser.print_help()
        return 1
    
    # Create and run the DevTools instance
    dev_tools = DevTools(args)
    return dev_tools.run()


if __name__ == "__main__":
    sys.exit(main())
