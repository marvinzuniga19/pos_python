#!/usr/bin/env python3
"""
Master test runner for POS System
Runs all tests with coverage and generates reports
"""
import sys
import os
import subprocess
from pathlib import Path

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


def print_header(text):
    """Print formatted header"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*70}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(70)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*70}{Colors.ENDC}\n")


def print_success(text):
    """Print success message"""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")


def print_error(text):
    """Print error message"""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")


def print_info(text):
    """Print info message"""
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")


def check_dependencies():
    """Check if all required dependencies are installed"""
    print_header("Checking Dependencies")
    
    required_packages = [
        'pytest',
        'pytest-cov',
        'sqlalchemy',
        'bcrypt',
        'jwt',
        'reportlab'
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print_success(f"{package} is installed")
        except ImportError:
            print_error(f"{package} is NOT installed")
            missing.append(package)
    
    if missing:
        print_error(f"\nMissing packages: {', '.join(missing)}")
        print_info("Install with: pip install -r requirements.txt")
        return False
    
    print_success("\nAll dependencies are installed!")
    return True


def run_tests(test_type="all"):
    """Run tests based on type"""
    
    # Base pytest command
    cmd = [
        "pytest",
        "tests/",
        "-v",
        "--tb=short",
        "--cov=pos_system",
        "--cov-report=term-missing",
        "--cov-report=html:htmlcov",
    ]
    
    # Add markers based on test type
    if test_type == "unit":
        cmd.extend(["-m", "unit"])
        print_header("Running Unit Tests")
    elif test_type == "integration":
        cmd.extend(["-m", "integration"])
        print_header("Running Integration Tests")
    elif test_type == "auth":
        cmd.extend(["-m", "auth"])
        print_header("Running Authentication Tests")
    elif test_type == "inventario":
        cmd.extend(["-m", "inventario"])
        print_header("Running Inventory Tests")
    elif test_type == "ventas":
        cmd.extend(["-m", "ventas"])
        print_header("Running Sales Tests")
    elif test_type == "invoice":
        cmd.extend(["-m", "invoice"])
        print_header("Running Invoice Tests")
    else:
        print_header("Running All Tests")
    
    # Run pytest
    try:
        result = subprocess.run(cmd, cwd=Path(__file__).parent)
        return result.returncode == 0
    except Exception as e:
        print_error(f"Error running tests: {e}")
        return False


def cleanup_test_files():
    """Clean up test database and generated files"""
    print_info("\nCleaning up test files...")
    
    test_files = [
        "./test_pos_system.db",
        "./test_factura.pdf",
        "./test_workflow_invoice.pdf"
    ]
    
    for file_path in test_files:
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                print_success(f"Removed {file_path}")
            except Exception as e:
                print_error(f"Could not remove {file_path}: {e}")


def show_coverage_report():
    """Display coverage report location"""
    print_header("Coverage Report")
    
    htmlcov_path = Path(__file__).parent / "htmlcov" / "index.html"
    
    if htmlcov_path.exists():
        print_success(f"HTML coverage report generated at:")
        print(f"  {Colors.OKBLUE}{htmlcov_path.absolute()}{Colors.ENDC}")
        print_info(f"\nOpen in browser: file://{htmlcov_path.absolute()}")
    else:
        print_error("Coverage report not found")


def main():
    """Main test runner"""
    print_header("POS System Test Suite")
    
    # Check if we're in the right directory
    if not Path("tests").exists():
        print_error("Tests directory not found!")
        print_info("Please run this script from the project root directory")
        sys.exit(1)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Parse command line arguments
    test_type = "all"
    if len(sys.argv) > 1:
        test_type = sys.argv[1].lower()
    
    # Run tests
    success = run_tests(test_type)
    
    # Show coverage report
    show_coverage_report()
    
    # Cleanup
    cleanup_test_files()
    
    # Final summary
    print_header("Test Summary")
    
    if success:
        print_success("All tests passed! ✓")
        print_info("\nNext steps:")
        print("  1. Review coverage report in htmlcov/index.html")
        print("  2. Check for any warnings or deprecations")
        print("  3. Run the application to verify functionality")
        sys.exit(0)
    else:
        print_error("Some tests failed! ✗")
        print_info("\nTroubleshooting:")
        print("  1. Check the test output above for details")
        print("  2. Review failed test cases")
        print("  3. Verify database configuration")
        print("  4. Check service implementations")
        sys.exit(1)


if __name__ == "__main__":
    # Available test types
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help']:
        print(f"""
{Colors.BOLD}POS System Test Runner{Colors.ENDC}

Usage: python run_tests.py [test_type]

Test Types:
  all          - Run all tests (default)
  unit         - Run only unit tests
  integration  - Run only integration tests
  auth         - Run only authentication tests
  inventario   - Run only inventory tests
  ventas       - Run only sales tests
  invoice      - Run only invoice tests

Examples:
  python run_tests.py              # Run all tests
  python run_tests.py unit         # Run unit tests only
  python run_tests.py integration  # Run integration tests only
        """)
        sys.exit(0)
    
    main()
