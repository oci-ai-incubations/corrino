#!/bin/bash

# Django Test Runner with Code Coverage
# This script runs Django tests and generates coverage reports

echo "Running Django tests with code coverage..."
echo "=========================================="

# Clear any previous coverage data
coverage erase

# Run tests with coverage
echo "Running tests..."
coverage run --source='.' manage.py test --settings=tests.django_settings

# Generate reports
echo ""
echo "Generating coverage reports..."
echo "------------------------------"

# Display coverage report in terminal
coverage report

# Generate HTML report
echo ""
echo "Generating HTML coverage report..."
coverage html
echo "HTML report generated in htmlcov/ directory"

# Generate XML report (useful for CI/CD)
coverage xml
echo "XML report generated as coverage.xml"

echo ""
echo "Coverage analysis complete!"
echo "=========================="
echo "- View the detailed HTML report by opening htmlcov/index.html in your browser"
echo "- Terminal summary is shown above"
echo "- XML report available at coverage.xml" 