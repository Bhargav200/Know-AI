#!/usr/bin/env python3
"""
Environment checker for the AI Agent project.

This script checks if all required tools and dependencies are properly installed
and configured for development.
"""
import os
import sys
import shutil
import platform
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# Add the project root to the Python path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Required tools and their minimum versions
REQUIRED_TOOLS = {
    "python": "3.10.0",
    "pip": "21.0.0",
    "docker": "20.10.0",
    "docker-compose": "1.29.0",
}

# Required Python packages and their minimum versions
REQUIRED_PACKAGES = {
    "fastapi": "0.95.2",
    "uvicorn": "0.22.0",
    "pydantic": "2.0.0",
    "sqlmodel": "0.0.8",
    "openai": "1.4.0",
    "tavily-python": "0.2.0",
    "trafilatura": "1.7.0",
    "pytest": "7.4.0",
}

# Required environment variables
REQUIRED_ENV_VARS = [
    "OPENAI_API_KEY",
]

# Optional environment variables (with defaults)
OPTIONAL_ENV_VARS = {
    "SEARCH_API_PROVIDER": "tavily",
    "TAVILY_API_KEY": "",
    "SERPAPI_API_KEY": "",
    "BRAVE_API_KEY": "",
    "DATABASE_URL": "sqlite:///reports.db",
    "DEBUG_USE_MOCK_SEARCH": "0",
    "DEBUG_USE_MOCK_LLM": "0",
    "LOG_LEVEL": "INFO",
}

# Colors for terminal output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'

def print_header(text: str) -> None:
    """Print a formatted header."""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{text}{Colors.ENDC}")
    print("=" * len(text))

def print_success(text: str) -> None:
    """Print a success message."""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")

def print_warning(text: str) -> None:
    """Print a warning message."""
    print(f"{Colors.WARNING}⚠ {text}{Colors.ENDC}")

def print_error(text: str) -> None:
    """Print an error message."""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")

def check_python_version() -> Tuple[bool, str]:
    """Check if Python version meets requirements."""
    required_version = tuple(map(int, REQUIRED_TOOLS["python"].split('.')))
    current_version = sys.version_info[:3]
    
    if current_version >= required_version:
        return True, f"Python {'.'.join(map(str, current_version))}"
    return False, f"Python {'.'.join(map(str, current_version))} (>= {'.'.join(map(str, required_version))} required)"

def check_tool_installed(tool: str) -> Tuple[bool, str]:
    """Check if a command-line tool is installed and meets version requirements."""
    try:
        # Special handling for Python
        if tool == "python":
            return check_python_version()
        
        # Check if the tool exists in PATH
        if shutil.which(tool) is None:
            return False, f"{tool} not found in PATH"
        
        # Get version for the tool
        version_output = subprocess.check_output(
            [tool, "--version"], 
            stderr=subprocess.STDOUT, 
            text=True
        )
        
        # Extract version number (simplified)
        version_str = version_output.split()[1]  # This works for most tools
        
        # Special handling for docker-compose
        if tool == "docker-compose":
            version_output = subprocess.check_output(
                [tool, "version", "--short"],
                stderr=subprocess.STDOUT,
                text=True
            )
            version_str = version_output.strip()
        
        # Compare versions
        required_version = REQUIRED_TOOLS[tool]
        if parse_version(version_str) >= parse_version(required_version):
            return True, f"{tool} {version_str}"
        else:
            return False, f"{tool} {version_str} (>= {required_version} required)"
    except Exception as e:
        return False, f"Error checking {tool}: {str(e)}"

def parse_version(version_str: str) -> Tuple[int, ...]:
    """Parse a version string into a tuple of integers for comparison."""
    # Remove any non-numeric/dot characters
    version_str = ''.join(c for c in version_str if c.isdigit() or c == '.')
    # Split into components and convert to integers
    return tuple(map(int, version_str.split('.')))

def check_python_package(package: str) -> Tuple[bool, str]:
    """Check if a Python package is installed and meets version requirements."""
    try:
        # Use importlib.metadata if available (Python 3.8+)
        try:
            from importlib.metadata import version as get_version
        except ImportError:
            from importlib_metadata import version as get_version
        
        installed_version = get_version(package)
        required_version = REQUIRED_PACKAGES[package]
        
        if parse_version(installed_version) >= parse_version(required_version):
            return True, f"{package} {installed_version}"
        else:
            return False, f"{package} {installed_version} (>= {required_version} required)"
    except ImportError:
        return False, f"{package} not installed"
    except Exception as e:
        return False, f"Error checking {package}: {str(e)}"

def check_env_vars() -> List[Tuple[str, bool, str]]:
    """Check if required environment variables are set."""
    results = []
    
    # Check required environment variables
    for var in REQUIRED_ENV_VARS:
        value = os.getenv(var)
        if value and value != f"your_{var.lower()}":
            results.append((var, True, value[:10] + "..." if len(value) > 10 else value))
        else:
            results.append((var, False, "Not set" if not value else "Using default value"))
    
    # Check optional environment variables
    for var, default in OPTIONAL_ENV_VARS.items():
        value = os.getenv(var, default)
        if value != default:
            display_value = value[:20] + "..." if len(value) > 20 else value
            results.append((var, True, f"{display_value} (default: {default})"))
        else:
            results.append((var, True, f"Using default: {default}"))
    
    return results

def check_directory_structure() -> List[Tuple[str, bool, str]]:
    """Check if the project directory structure is correct."""
    required_dirs = [
        "app",
        "app/static",
        "app/templates",
        "tests",
        "scripts",
    ]
    
    required_files = [
        "app/__init__.py",
        "app/main.py",
        "app/config.py",
        "app/db.py",
        "app/search.py",
        "app/extract.py",
        "app/summarize.py",
        "app/worker.py",
        "requirements.txt",
        ".env.example",
        "Dockerfile",
        "docker-compose.yml",
        "Makefile",
    ]
    
    results = []
    
    # Check directories
    for dir_path in required_dirs:
        path = PROJECT_ROOT / dir_path
        if path.exists() and path.is_dir():
            results.append((f"Directory: {dir_path}", True, "Exists"))
        else:
            results.append((f"Directory: {dir_path}", False, "Missing"))
    
    # Check files
    for file_path in required_files:
        path = PROJECT_ROOT / file_path
        if path.exists() and path.is_file():
            results.append((f"File: {file_path}", True, "Exists"))
        else:
            results.append((f"File: {file_path}", False, "Missing"))
    
    return results

def run_checks() -> bool:
    """Run all environment checks and return True if all checks pass."""
    all_checks_passed = True
    
    # Check system tools
    print_header("System Tools")
    for tool in REQUIRED_TOOLS.keys():
        success, message = check_tool_installed(tool)
        if success:
            print_success(f"{tool}: {message}")
        else:
            print_error(f"{tool}: {message}")
            all_checks_passed = False
    
    # Check Python packages
    print_header("Python Packages")
    for package in REQUIRED_PACKAGES.keys():
        success, message = check_python_package(package)
        if success:
            print_success(f"{package}: {message}")
        else:
            print_error(f"{package}: {message}")
            all_checks_passed = False
    
    # Check environment variables
    print_header("Environment Variables")
    for var, is_set, value in check_env_vars():
        if var in REQUIRED_ENV_VARS:
            if is_set and not value.startswith("your_"):
                print_success(f"{var}: Set")
            else:
                print_error(f"{var}: Not set or using default value")
                all_checks_passed = False
        else:
            print_success(f"{var}: {value}")
    
    # Check directory structure
    print_header("Project Structure")
    for item, exists, status in check_directory_structure():
        if exists:
            print_success(f"{item}: {status}")
        else:
            print_error(f"{item}: {status}")
            all_checks_passed = False
    
    return all_checks_passed

def main() -> int:
    """Main entry point."""
    print(f"{Colors.HEADER}{Colors.BOLD}AI Agent Environment Checker{Colors.ENDC}\n")
    print(f"Project root: {PROJECT_ROOT}\n")
    
    all_checks_passed = run_checks()
    
    print("\n" + "=" * 80)
    if all_checks_passed:
        print(f"{Colors.OKGREEN}{Colors.BOLD}✓ All checks passed! You're ready to develop.{Colors.ENDC}")
    else:
        print(f"{Colors.WARNING}{Colors.BOLD}⚠ Some checks failed. Please address the issues above before continuing.{Colors.ENDC}")
    
    return 0 if all_checks_passed else 1

if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
