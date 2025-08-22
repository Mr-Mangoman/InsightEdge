#!/usr/bin/env python3
"""
Development environment setup script for InsightEdge Credit Intelligence Platform.
"""

import os
import subprocess
import sys
from pathlib import Path


def run_command(command, description):
    """Run a shell command and handle errors."""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e.stderr}")
        return None


def check_python_version():
    """Check if Python version is 3.9 or higher."""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 9):
        print("❌ Python 3.9+ is required")
        sys.exit(1)
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} detected")


def setup_virtual_environment():
    """Create and activate virtual environment."""
    venv_path = Path("venv")
    
    if not venv_path.exists():
        run_command("python -m venv venv", "Creating virtual environment")
    else:
        print("✅ Virtual environment already exists")
    
    # Activation instructions
    if os.name == 'nt':  # Windows
        activate_cmd = "venv\\Scripts\\activate"
    else:  # Unix/Linux/macOS
        activate_cmd = "source venv/bin/activate"
    
    print(f"📝 To activate virtual environment, run: {activate_cmd}")


def install_dependencies():
    """Install Python dependencies."""
    pip_cmd = "venv/Scripts/pip" if os.name == 'nt' else "venv/bin/pip"
    
    run_command(f"{pip_cmd} install --upgrade pip", "Upgrading pip")
    run_command(f"{pip_cmd} install -r requirements.txt", "Installing Python dependencies")
    
    # Install spaCy model
    python_cmd = "venv/Scripts/python" if os.name == 'nt' else "venv/bin/python"
    run_command(f"{python_cmd} -m spacy download en_core_web_sm", "Installing spaCy English model")


def setup_environment_file():
    """Create .env file from template if it doesn't exist."""
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists() and env_example.exists():
        run_command("copy .env.example .env" if os.name == 'nt' else "cp .env.example .env", 
                   "Creating .env file from template")
        print("📝 Please edit .env file with your configuration")
    else:
        print("✅ .env file already exists")


def check_external_dependencies():
    """Check if external dependencies are available."""
    dependencies = [
        ("git", "Git version control"),
        ("node", "Node.js for frontend development"),
        ("npm", "NPM package manager"),
    ]
    
    for cmd, description in dependencies:
        result = run_command(f"{cmd} --version", f"Checking {description}")
        if result is None:
            print(f"⚠️  {description} not found - install it for full functionality")


def main():
    """Main setup function."""
    print("🚀 Setting up InsightEdge Credit Intelligence Platform development environment\n")
    
    # Check prerequisites
    check_python_version()
    check_external_dependencies()
    
    # Setup Python environment
    setup_virtual_environment()
    install_dependencies()
    setup_environment_file()
    
    print("\n🎉 Development environment setup completed!")
    print("\nNext steps:")
    print("1. Activate virtual environment:")
    if os.name == 'nt':
        print("   venv\\Scripts\\activate")
    else:
        print("   source venv/bin/activate")
    
    print("2. Configure your .env file with API keys and database settings")
    print("3. Set up PostgreSQL and Redis databases")
    print("4. Run database migrations: alembic upgrade head")
    print("5. Start the development server: uvicorn src.api.main:app --reload")
    print("\nFor detailed instructions, see README.md")


if __name__ == "__main__":
    main()