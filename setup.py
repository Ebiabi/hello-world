#!/usr/bin/env python3
"""Setup script for the Solana Memecoin Trading Bot."""

import os
import sys
import subprocess
import shutil
from pathlib import Path


def run_command(command, description):
    """Run a command and handle errors."""
    print(f"🔧 {description}...")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed: {e.stderr}")
        return False


def check_python_version():
    """Check if Python version is compatible."""
    print("🐍 Checking Python version...")
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True


def install_dependencies():
    """Install Python dependencies."""
    print("📦 Installing Python dependencies...")
    
    # Upgrade pip first
    if not run_command(f"{sys.executable} -m pip install --upgrade pip", "Upgrading pip"):
        return False
    
    # Install requirements
    if not run_command(f"{sys.executable} -m pip install -r requirements.txt", "Installing dependencies"):
        return False
    
    return True


def setup_environment():
    """Set up environment configuration."""
    print("⚙️ Setting up environment configuration...")
    
    env_example = Path(".env.example")
    env_file = Path(".env")
    
    if not env_example.exists():
        print("❌ .env.example file not found")
        return False
    
    if env_file.exists():
        print("⚠️ .env file already exists, skipping creation")
        print("💡 Please review your .env file to ensure all required variables are set")
    else:
        try:
            shutil.copy(env_example, env_file)
            print("✅ Created .env file from template")
            print("⚠️ IMPORTANT: Please edit .env file with your actual configuration!")
        except Exception as e:
            print(f"❌ Failed to create .env file: {e}")
            return False
    
    return True


def validate_configuration():
    """Validate the configuration file."""
    print("🔍 Validating configuration...")
    
    try:
        from config import config
        
        # Check required fields
        required_fields = [
            "telegram_bot_token",
            "telegram_chat_id",
            "solana_private_key",
            "solana_wallet_address"
        ]
        
        missing_fields = []
        for field in required_fields:
            value = getattr(config, field, None)
            if not value or value == f"your_{field}_here" or "your_" in str(value):
                missing_fields.append(field)
        
        if missing_fields:
            print("⚠️ Configuration incomplete. Please set the following in your .env file:")
            for field in missing_fields:
                print(f"   - {field.upper()}")
            print("\n💡 See README.md for detailed configuration instructions")
            return False
        
        print("✅ Configuration validation passed")
        return True
        
    except ImportError as e:
        print(f"❌ Failed to import configuration: {e}")
        print("💡 This might be due to missing dependencies. Try running setup again.")
        return False
    except Exception as e:
        print(f"❌ Configuration validation failed: {e}")
        return False


def create_systemd_service():
    """Create systemd service file for Linux systems."""
    if sys.platform != "linux":
        return True
    
    print("🐧 Creating systemd service file...")
    
    current_dir = Path.cwd()
    python_path = sys.executable
    user = os.getenv("USER", "unknown")
    
    service_content = f"""[Unit]
Description=Solana Memecoin Trading Bot
After=network.target

[Service]
Type=simple
User={user}
WorkingDirectory={current_dir}
ExecStart={python_path} main.py
Restart=always
RestartSec=10
Environment=PYTHONPATH={current_dir}

[Install]
WantedBy=multi-user.target
"""
    
    service_file = Path("solana-memecoin-bot.service")
    try:
        with open(service_file, "w") as f:
            f.write(service_content)
        
        print(f"✅ Systemd service file created: {service_file}")
        print("💡 To install the service, run:")
        print(f"   sudo cp {service_file} /etc/systemd/system/")
        print("   sudo systemctl daemon-reload")
        print("   sudo systemctl enable solana-memecoin-bot")
        print("   sudo systemctl start solana-memecoin-bot")
        
    except Exception as e:
        print(f"⚠️ Failed to create systemd service file: {e}")
    
    return True


def display_next_steps():
    """Display next steps for the user."""
    print("\n" + "="*50)
    print("🎉 Setup completed!")
    print("="*50)
    print("\n📋 Next steps:")
    print("1. Edit the .env file with your actual configuration:")
    print("   - Telegram bot token and chat ID")
    print("   - Solana wallet private key and address")
    print("   - Smart wallet addresses to monitor")
    print("   - API keys (optional but recommended)")
    print("")
    print("2. Ensure your Solana wallet has sufficient SOL for trading")
    print("")
    print("3. Test the bot configuration:")
    print("   python main.py")
    print("")
    print("4. For production deployment:")
    print("   - Use a VPS or dedicated server")
    print("   - Set up monitoring and alerts")
    print("   - Configure firewall and security")
    print("")
    print("⚠️ IMPORTANT SECURITY NOTES:")
    print("- Use a dedicated wallet for trading")
    print("- Keep your private keys secure")
    print("- Start with small amounts for testing")
    print("- Monitor the bot regularly")
    print("")
    print("📖 For detailed instructions, see README.md")
    print("🆘 For support, check the logs and Telegram notifications")


def main():
    """Main setup function."""
    print("🚀 Solana Memecoin Trading Bot Setup")
    print("="*40)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Setup environment
    if not setup_environment():
        print("❌ Failed to setup environment")
        sys.exit(1)
    
    # Validate configuration
    if not validate_configuration():
        print("⚠️ Configuration needs attention")
        print("💡 Please edit your .env file and run this setup again")
    
    # Create systemd service (Linux only)
    create_systemd_service()
    
    # Display next steps
    display_next_steps()
    
    print("\n✅ Setup completed successfully!")


if __name__ == "__main__":
    main()