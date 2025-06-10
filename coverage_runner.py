#!/usr/bin/env python
"""
Django Test Coverage Runner

This script provides an easy way to run Django tests with code coverage analysis.
It can be used as an alternative to the shell script or integrated into other Python workflows.
"""

import os
import sys
import subprocess
from pathlib import Path

def run_command(command, description=""):
    """Run a shell command and handle errors."""
    if description:
        print(f"{description}")
        print("-" * len(description))
    
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        if result.stdout:
            print(result.stdout)
        return True
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {command}")
        print(f"Exit code: {e.returncode}")
        if e.stdout:
            print(f"STDOUT: {e.stdout}")
        if e.stderr:
            print(f"STDERR: {e.stderr}")
        return False

def main():
    """Run Django tests with code coverage."""
    
    print("Django Test Coverage Runner")
    print("=" * 40)
    
    # Check if coverage is installed
    try:
        import coverage
        print(f"Coverage module found (version: {coverage.__version__})")
    except ImportError:
        print("Coverage module not found. Install it with: pip install coverage")
        sys.exit(1)
    
    # Check if we're in a Django project directory
    if not Path("manage.py").exists():
        print("manage.py not found. Please run this script from the Django project root directory.")
        sys.exit(1)
    
    print("Django project detected")
    
    # Clear previous coverage data
    if not run_command("coverage erase", "Clearing previous coverage data"):
        sys.exit(1)
    
    # Run tests with coverage
    if not run_command("coverage run --source='.' manage.py test --settings=tests.django_settings", "Running Django tests with coverage"):
        print("Tests failed, but continuing with coverage report generation...")
    
    # Generate coverage reports
    run_command("coverage report", "Generating terminal coverage report")
    run_command("coverage html", "Generating HTML coverage report")
    run_command("coverage xml", "Generating XML coverage report")
    
    print("=" * 50)
    print("Coverage analysis complete!")
    print("=" * 50)
    print(" Reports generated:")
    print(" -  Terminal summary: displayed above")
    print(" -  HTML report: htmlcov/index.html")
    print(" -  XML report: coverage.xml")
    print("Tip: Open htmlcov/index.html in your browser for detailed coverage analysis")

if __name__ == "__main__":
    main() 