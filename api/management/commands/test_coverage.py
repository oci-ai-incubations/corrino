"""
Django management command for running tests with code coverage.

Usage:
    python manage.py test_coverage
    python manage.py test_coverage --html-only
    python manage.py test_coverage --no-html
    python manage.py test_coverage api.tests.DeploymentModelTest
"""

import os
import sys
import subprocess
from django.core.management.base import BaseCommand, CommandError
from django.conf import settings


class Command(BaseCommand):
    help = 'Run Django tests with code coverage analysis'

    def add_arguments(self, parser):
        parser.add_argument(
            'test_labels',
            nargs='*',
            help='Specific test labels to run (e.g., app.tests.TestClass)',
        )
        parser.add_argument(
            '--html-only',
            action='store_true',
            help='Generate only HTML coverage report',
        )
        parser.add_argument(
            '--no-html',
            action='store_true',
            help='Skip HTML coverage report generation',
        )
        parser.add_argument(
            '--fail-under',
            type=float,
            help='Fail if coverage is below this percentage',
        )
        parser.add_argument(
            '--branch',
            action='store_true',
            help='Include branch coverage analysis',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('Django Test Coverage Runner')
        )
        self.stdout.write('=' * 40)

        # Check if coverage is available
        try:
            import coverage
            self.stdout.write(
                self.style.SUCCESS(f'Coverage module found (version: {coverage.__version__})')
            )
        except ImportError:
            raise CommandError(
                'Coverage module not found. Install it with: pip install coverage django-coverage-plugin'
            )

        # Clear previous coverage data
        self._run_command(['coverage', 'erase'], 'Clearing previous coverage data')

        # Build test command
        test_command = ['coverage', 'run']
        
        if options['branch']:
            test_command.append('--branch')
        
        # Always use test settings for coverage testing unless explicitly overridden
        test_command.extend(['--source=.', 'manage.py', 'test'])
        
        # Add test settings if not already specified
        if '--settings=' not in ' '.join(sys.argv):
            test_command.append('--settings=project.test_settings')
            self.stdout.write("Using test settings for coverage analysis")
        
        # Add specific test labels if provided
        if options['test_labels']:
            test_command.extend(options['test_labels'])

        # Run tests with coverage
        success = self._run_command(
            test_command, 
            'Running Django tests with coverage',
            show_output=True
        )

        if not success:
            self.stdout.write(
                self.style.WARNING('Some tests failed, but continuing with coverage report generation...')
            )

        # Generate reports based on options
        if not options['html_only']:
            self._run_command(['coverage', 'report'], 'Generating terminal coverage report')
            
            # Check fail-under threshold
            if options['fail_under']:
                try:
                    result = subprocess.run(
                        ['coverage', 'report', f'--fail-under={options["fail_under"]}'],
                        capture_output=True,
                        text=True
                    )
                    if result.returncode != 0:
                        raise CommandError(
                            f'Coverage below {options["fail_under"]}% threshold'
                        )
                except subprocess.CalledProcessError:
                    raise CommandError(
                        f'Coverage below {options["fail_under"]}% threshold'
                    )

        if not options['no_html']:
            self._run_command(['coverage', 'html'], 'Generating HTML coverage report')
            self.stdout.write(
                self.style.SUCCESS('HTML report generated in htmlcov/ directory')
            )

        # Always generate XML report for CI/CD
        self._run_command(['coverage', 'xml'], 'Generating XML coverage report')

        # Final summary
        self.stdout.write('')
        self.stdout.write('=' * 50)
        self.stdout.write(self.style.SUCCESS('Coverage analysis complete!'))
        self.stdout.write('=' * 50)
        self.stdout.write('Reports generated:')
        
        if not options['html_only']:
            self.stdout.write('  - Terminal summary: displayed above')
        if not options['no_html']:
            self.stdout.write('  - HTML report: htmlcov/index.html')
        
        self.stdout.write('  - XML report: coverage.xml')
        
        if not options['no_html']:
            self.stdout.write('')
            self.stdout.write(
                'Tip: Open htmlcov/index.html in your browser for detailed coverage analysis'
            )

    def _run_command(self, command, description="", show_output=False):
        """Run a shell command and handle errors."""
        if description:
            self.stdout.write(f"{description}")
            self.stdout.write("-" * len(description))

        try:
            if show_output:
                # Show output in real-time for test execution
                result = subprocess.run(command, check=True)
                return result.returncode == 0
            else:
                result = subprocess.run(
                    command, 
                    check=True, 
                    capture_output=True, 
                    text=True
                )
                if result.stdout:
                    self.stdout.write(result.stdout)
                return True
        except subprocess.CalledProcessError as e:
            self.stdout.write(
                self.style.ERROR(f"Error running command: {' '.join(command)}")
            )
            self.stdout.write(self.style.ERROR(f"Exit code: {e.returncode}"))
            if hasattr(e, 'stdout') and e.stdout:
                self.stdout.write(f"STDOUT: {e.stdout}")
            if hasattr(e, 'stderr') and e.stderr:
                self.stdout.write(self.style.ERROR(f"STDERR: {e.stderr}"))
            return False
        except FileNotFoundError:
            self.stdout.write(
                self.style.ERROR(f"Command not found: {command[0]}")
            )
            return False 