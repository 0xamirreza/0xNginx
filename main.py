#!/usr/bin/env python3

import os
import sys
import subprocess
import json
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import time

class NginxManager:
    def __init__(self):
        self.config_dir = "/etc/nginx"
        self.sites_available = "/etc/nginx/sites-available"
        self.sites_enabled = "/etc/nginx/sites-enabled"
        self.settings_dir = "/root/.0xnginx"
        self.ensure_directories()
        
        # Optimization options
        self.static_options = [
            "HSTS", "CSP", "X-Frame-Options", "X-Content-Type-Options",
            "Referrer-Policy", "Permissions-Policy", "Block-dotfiles",
            "HTTP/2", "HTTP/3", "TLS", "Gzip", "Brotli", "Cache-long-term",
            "X-Cache-Status", "Rate-limiting", "Connection-limiting",
            "Block-methods", "Access-logs", "stub-status"
        ]
        
        self.reverse_proxy_options = [
            "HSTS", "CSP", "X-Frame-Options", "X-Content-Type-Options",
            "Referrer-Policy", "Permissions-Policy", "Block-dotfiles",
            "HTTP/2", "HTTP/3", "TLS", "Gzip", "Brotli", "Cache-HTML",
            "X-Cache-Status", "Upstream", "Health-check", "Failover",
            "Keepalive", "Rate-limiting", "Connection-limiting",
            "Method-allowlist", "Request-timeouts", "Microcaching",
            "Multiple-upstreams", "Circuit-breaker", "OCSP-stapling"
        ]

    def ensure_directories(self):
        """Create necessary directories if they don't exist"""
        Path(self.settings_dir).mkdir(parents=True, exist_ok=True)

    def read_file_with_encoding(self, file_path: Path) -> tuple:
        """Read file with proper encoding handling"""
        for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
                return content, encoding
            except UnicodeDecodeError:
                continue
        return None, None

    def run_command(self, command: List[str], check: bool = True, interactive: bool = False) -> Tuple[bool, str]:
        """Run a shell command and return success status and output"""
        try:
            if interactive:
                result = subprocess.run(command, check=check)
                if check:
                    return True, ""
                return result.returncode == 0, ""

            result = subprocess.run(command, capture_output=True, text=True, check=check)
            if check:
                return True, result.stdout

            success = result.returncode == 0
            output = result.stdout if result.stdout else result.stderr
            return success, output

        except subprocess.CalledProcessError as e:
            error_msg = e.stderr if getattr(e, 'stderr', None) else str(e)
            return False, error_msg
        except Exception as e:
            return False, str(e)

    def is_command_available(self, command: str) -> bool:
        """Check if a command exists on the system"""
        success, _ = self.run_command(["which", command], check=False)
        return success

    def check_editor_available(self, editor: str) -> bool:
        """Check if an editor is available on the system"""
        return self.is_command_available(editor)

    def is_package_installed(self, package: str) -> bool:
        """Check if a Debian package is installed"""
        success, _ = self.run_command(["dpkg", "-s", package], check=False)
        return success

    def ensure_dependencies(self) -> bool:
        """Ensure nginx and certbot packages are available"""
        packages_to_install = []

        if not self.is_command_available("nginx"):
            packages_to_install.append("nginx")

        if not self.is_command_available("certbot"):
            packages_to_install.extend(["certbot", "python3-certbot-nginx"])
        elif not self.is_package_installed("python3-certbot-nginx"):
            packages_to_install.append("python3-certbot-nginx")

        # Remove duplicates while preserving order
        if packages_to_install:
            packages_to_install = list(dict.fromkeys(packages_to_install))

        if not packages_to_install:
            return True

        if not self.is_command_available("apt-get"):
            print("❌ 'apt-get' is not available. Please install the following packages manually:")
            print(f"   {' '.join(packages_to_install)}")
            return False

        print("🔧 Installing missing dependencies: " + ' '.join(packages_to_install))

        update_success, _ = self.run_command(["apt-get", "update"], interactive=True)
        if not update_success:
            print("❌ Failed to update package list. Please check your package manager configuration.")
            return False

        install_cmd = ["apt-get", "install", "-y"] + packages_to_install
        install_success, _ = self.run_command(install_cmd, interactive=True)
        if not install_success:
            print("❌ Failed to install required packages. Please resolve the issues above and try again.")
            return False

        print("✅ Dependencies installed successfully.")
        return True

    def check_nginx_status(self) -> bool:
        """Check if nginx is running"""
        success, _ = self.run_command(["systemctl", "is-active", "nginx"], check=False)
        if success:
            print("✅ Nginx is active and running")
            return True
        else:
            print("❌ Nginx is not running or has issues")
            return False

    def clear_screen(self):
        """Clear the terminal screen"""
        os.system('clear' if os.name == 'posix' else 'cls')

    def show_banner(self):
        """Display the application banner"""
        print("------------------------------------")
        print(" dP\"Yb  Yb  dP 88b 88  dP\"\"b8 88 88b 88 Yb  dP ")
        print("dP   Yb  YbdP  88Yb88 dP   `\" 88 88Yb88  YbdP  ")
        print("Yb   dP  dPYb  88 Y88 Yb  \"88 88 88 Y88  dPYb  ")
        print(" YbodP  dP  Yb 88  Y8  YboodP 88 88  Y8 dP  Yb ")
        print("by 0xv - Amirreza Sedighi")
        print("------------------------------------")
        print("0xNginx | Simple Management Tool")
        print("------------------------------------")

    def save_optimization_settings(self, domain: str, settings: List[str]):
        """Save optimization settings for a domain"""
        settings_file = Path(self.settings_dir) / f"{domain}_optimizations.txt"
        with open(settings_file, 'w') as f:
            f.write(' '.join(settings))

    def load_optimization_settings(self, domain: str) -> List[str]:
        """Load optimization settings for a domain"""
        settings_file = Path(self.settings_dir) / f"{domain}_optimizations.txt"
        if settings_file.exists():
            with open(settings_file, 'r') as f:
                content = f.read().strip()
                return content.split() if content else []
        return []

    def interactive_checkbox_selection(self, title: str, options: List[str], domain: str, server_type: str) -> List[str]:
        """Interactive checkbox selection with arrow key navigation"""
        import termios
        import tty
        
        selected = [False] * len(options)
        current_index = 0
        
        # Load current optimizations from the actual configuration file
        config_file = Path(self.sites_available) / domain
        if config_file.exists():
            current_optimizations = self.get_current_optimizations(config_file, server_type)
            for opt in current_optimizations:
                if opt in options:
                    index = options.index(opt)
                    selected[index] = True
        else:
            # Fallback to previous settings if config file doesn't exist
            previous_settings = self.load_optimization_settings(domain)
            for setting in previous_settings:
                if setting.isalpha() and len(setting) == 1:
                    index = ord(setting.lower()) - ord('a')
                    if 0 <= index < len(options):
                        selected[index] = True
        
        def display_menu():
            self.clear_screen()
            print()
            print(title)
            print("=" * 46)
            print()
            print("Use UP/DOWN arrows to navigate, SPACE to select/deselect, ENTER to save, ESC to cancel")
            print()
            
            option_index = 0
            
            # Security category (a-g)
            print("🔒 Security:")
            for i in range(7):
                if option_index < len(options):
                    option = options[option_index]
                    checkbox = "[x]" if selected[option_index] else "[ ]"
                    
                    if option_index == current_index:
                        print(f">>> {checkbox} {option} <<<")
                    else:
                        print(f"    {checkbox} {option}")
                    option_index += 1
            
            print()
            print("⚡ Performance:")
            for i in range(7):
                if option_index < len(options):
                    option = options[option_index]
                    checkbox = "[x]" if selected[option_index] else "[ ]"
                    
                    if option_index == current_index:
                        print(f">>> {checkbox} {option} <<<")
                    else:
                        print(f"    {checkbox} {option}")
                    option_index += 1
            
            if server_type == "reverse_proxy":
                print()
                print("🔄 Backend Management:")
                for i in range(6):
                    if option_index < len(options):
                        option = options[option_index]
                        checkbox = "[x]" if selected[option_index] else "[ ]"
                        
                        if option_index == current_index:
                            print(f">>> {checkbox} {option} <<<")
                        else:
                            print(f"    {checkbox} {option}")
                        option_index += 1
            
            print()
            print("🛡️ Advanced:")
            while option_index < len(options):
                option = options[option_index]
                checkbox = "[x]" if selected[option_index] else "[ ]"
                
                if option_index == current_index:
                    print(f">>> {checkbox} {option} <<<")
                else:
                    print(f"    {checkbox} {option}")
                option_index += 1
            
            print()
            print("Press ENTER to apply selected optimizations")
        
        def get_key():
            """Get a single keypress from the user"""
            fd = sys.stdin.fileno()
            old_settings = termios.tcgetattr(fd)
            try:
                tty.setraw(sys.stdin.fileno())
                key = sys.stdin.read(1)
                if key == '\x1b':  # ESC sequence
                    key += sys.stdin.read(2)
                return key
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        
        try:
            while True:
                display_menu()
                key = get_key()
                
                if key == '\x1b[A':  # Up arrow
                    current_index = max(0, current_index - 1)
                elif key == '\x1b[B':  # Down arrow
                    current_index = min(len(options) - 1, current_index + 1)
                elif key == ' ':  # Space - toggle selection
                    selected[current_index] = not selected[current_index]
                elif key == '\r':  # Enter - confirm
                    break
                elif key == '\x1b':  # ESC - cancel
                    return []
        
        except KeyboardInterrupt:
            return []
        
        # Build result
        result = []
        for i, is_selected in enumerate(selected):
            if is_selected:
                result.append(chr(ord('a') + i))
        
        # Save settings
        if result:
            self.save_optimization_settings(domain, result)
        
        return result

    def create_static_server_block(self):
        """Create a static file server block"""
        print("Enter domain name (e.g., example.com):")
        domain_name = input().strip()
        
        if not domain_name:
            print("Domain name cannot be empty")
            return False
        
        print("Enter path for static files (e.g., /var/www/example.com):")
        static_path = input().strip()
        
        if not static_path:
            print("Static path cannot be empty")
            return False
        
        # Create directory if it doesn't exist
        Path(static_path).mkdir(parents=True, exist_ok=True)
        
        # Basic configuration
        config = f"""server {{
    listen 80;
    server_name {domain_name} www.{domain_name};
    root {static_path};
    index index.html index.htm index.php;

    location / {{
        try_files $uri $uri/ =404;
    }}
}}"""
        
        # Write configuration
        config_file = Path(self.sites_available) / domain_name
        with open(config_file, 'w') as f:
            f.write(config)
        
        # Create symlink
        symlink_path = Path(self.sites_enabled) / domain_name
        if symlink_path.exists():
            symlink_path.unlink()
        symlink_path.symlink_to(config_file)
        
        # Test and reload nginx
        return self.test_and_reload_nginx("Static server block created")

    def create_reverse_proxy_server_block(self):
        """Create a reverse proxy server block"""
        print("Enter domain name (e.g., example.com):")
        domain_name = input().strip()
        
        if not domain_name:
            print("Domain name cannot be empty")
            return False
        
        print("Enter proxy pass address (e.g., http://0.0.0.0:8000):")
        proxy_pass = input().strip()
        
        if not proxy_pass:
            print("Proxy pass cannot be empty")
            return False
        
        # Basic configuration
        config = f"""server {{
    listen 80;
    server_name {domain_name} www.{domain_name};

    location / {{
        proxy_pass {proxy_pass};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }}
}}"""
        
        # Write configuration
        config_file = Path(self.sites_available) / domain_name
        with open(config_file, 'w') as f:
            f.write(config)
        
        # Create symlink
        symlink_path = Path(self.sites_enabled) / domain_name
        if symlink_path.exists():
            symlink_path.unlink()
        symlink_path.symlink_to(config_file)
        
        # Test and reload nginx
        return self.test_and_reload_nginx("Reverse proxy server block created")

    def test_and_reload_nginx(self, success_message: str) -> bool:
        """Test nginx configuration and reload if successful"""
        success, output = self.run_command(["nginx", "-t"])
        if success:
            success, _ = self.run_command(["systemctl", "reload", "nginx"])
            if success:
                print(f"✅ {success_message} and nginx reloaded successfully")
                return True
            else:
                print("❌ Failed to reload nginx")
                return False
        else:
            print("❌ Nginx configuration test failed")
            print(output)
            
            # Check if it's an SSL certificate error and offer to fix it
            if "BIO_new_file() failed" in output and "fullchain.pem" in output:
                print("\n🔧 SSL certificate error detected. Would you like to clean up SSL references?")
                fix_ssl = input("Remove SSL directives from configurations? (y/n): ").lower()
                if fix_ssl == 'y':
                    self.cleanup_ssl_references()
                    return self.test_and_reload_nginx(success_message)
            
            return False

    def cleanup_ssl_references(self):
        """Clean up SSL references from configurations when certificates are missing"""
        print("Cleaning up SSL references...")
        
        config_files = list(Path(self.sites_available).glob("*"))
        for config_file in config_files:
            if 'backup' in config_file.name:
                continue
                
            try:
                with open(config_file, 'r') as f:
                    content = f.read()
                
                original_content = content
                
                # Remove SSL-related directives
                ssl_directives = [
                    r'listen\s+443[^;]*;',
                    r'ssl_certificate[^;]*;',
                    r'ssl_certificate_key[^;]*;',
                    r'ssl_stapling[^;]*;',
                    r'ssl_stapling_verify[^;]*;',
                    r'ssl_trusted_certificate[^;]*;',
                ]
                
                for directive in ssl_directives:
                    content = re.sub(directive, '', content, flags=re.MULTILINE)
                
                # Clean up empty lines
                content = re.sub(r'\n\s*\n\s*\n', '\n\n', content)
                
                if content != original_content:
                    with open(config_file, 'w') as f:
                        f.write(content)
                    print(f"✅ Cleaned SSL references from {config_file.name}")
                
            except Exception as e:
                print(f"❌ Error cleaning {config_file.name}: {e}")

    def list_domains(self):
        """List all available server blocks"""
        print("Available server blocks:")
        print("------------------------")
        
        config_files = list(Path(self.sites_available).glob("*"))
        if not config_files:
            print("No server blocks found.")
            return
        
        # Filter out backup files
        active_config_files = [f for f in sorted(config_files) if 'backup' not in f.name]
        
        if not active_config_files:
            print("No active server blocks found.")
            return
        
        for config_file in active_config_files:
            filename = config_file.name
            
            # Check if enabled
            symlink_path = Path(self.sites_enabled) / filename
            status = "[ENABLED]" if symlink_path.is_symlink() else "[DISABLED]"
            
            print(f"{status} {filename}")
            
            # Read and parse configuration
            try:
                with open(config_file, 'r') as f:
                    content = f.read()
                    
                # Extract server names
                server_names_match = re.search(r'server_name\s+([^;]+);', content)
                if server_names_match:
                    server_names = server_names_match.group(1).strip()
                    print(f"  Domains: {server_names}")
                
                # Extract listening ports
                listen_match = re.search(r'listen\s+([^;]+);', content)
                if listen_match:
                    listen_ports = listen_match.group(1).strip()
                    print(f"  Ports: {listen_ports}")
                
                # Determine type and extract relevant info
                if 'proxy_pass' in content:
                    proxy_match = re.search(r'proxy_pass\s+([^;]+);', content)
                    proxy_pass = proxy_match.group(1).strip() if proxy_match else "Unknown"
                    print(f"  Type: Reverse Proxy")
                    print(f"  Proxy: {proxy_pass}")
                elif 'root' in content:
                    root_match = re.search(r'root\s+([^;]+);', content)
                    root_path = root_match.group(1).strip() if root_match else "Unknown"
                    print(f"  Type: Static Files")
                    print(f"  Root: {root_path}")
                else:
                    print(f"  Type: Unknown")
                
                # Check for optimization settings
                optimizations = self.load_optimization_settings(filename)
                if optimizations:
                    print(f"  Optimizations: {' '.join(optimizations)}")
                
            except Exception as e:
                print(f"  Error reading config: {e}")
            
            print()

    def check_nginx_features(self) -> dict:
        """Check which nginx features are available"""
        features = {
            'http2': False,
            'http3': False,
            'brotli': False,
            'quic': False
        }
        
        # Check nginx version and modules
        success, output = self.run_command(["nginx", "-V"])
        if success:
            if 'http_v2_module' in output:
                features['http2'] = True
            if 'http_v3_module' in output or 'ngx_http_v3_module' in output:
                features['http3'] = True
            if 'ngx_brotli' in output or 'brotli' in output:
                features['brotli'] = True
            if 'quic' in output.lower():
                features['quic'] = True
        
        return features

    def modify_blocks(self):
        """Modify server blocks with optimizations"""
        print("Select a server block to modify:")
        
        config_files = list(Path(self.sites_available).glob("*"))
        if not config_files:
            print("No server blocks found.")
            return
        
        # Filter out backup files
        active_config_files = [f for f in sorted(config_files) if 'backup' not in f.name]
        
        if not active_config_files:
            print("No active server blocks found.")
            return
        
        # Display available blocks
        domains = []
        domain_types = []
        domain_configs = []
        domain_roots = []
        domain_proxies = []
        
        for i, config_file in enumerate(active_config_files):
            filename = config_file.name
            
            # Check if enabled
            symlink_path = Path(self.sites_enabled) / filename
            status = "[ENABLED]" if symlink_path.is_symlink() else "[DISABLED]"
            
            # Read and parse configuration
            try:
                with open(config_file, 'r') as f:
                    content = f.read()
                
                # Extract server names
                server_names_match = re.search(r'server_name\s+([^;]+);', content)
                server_names = server_names_match.group(1).strip() if server_names_match else "No domains found"
                
                # Determine type
                if 'proxy_pass' in content:
                    proxy_match = re.search(r'proxy_pass\s+([^;]+);', content)
                    proxy_pass = proxy_match.group(1).strip() if proxy_match else "Unknown"
                    server_type = "Reverse Proxy"
                    domains.append(filename)
                    domain_types.append("reverse_proxy")
                    domain_configs.append(config_file)
                    domain_roots.append("")
                    domain_proxies.append(proxy_pass)
                    print(f"{len(domains)}) {status} {filename} [{server_type}]")
                    print(f"   Domains: {server_names}")
                    print(f"   Proxy: {proxy_pass}")
                    print()
                elif 'root' in content:
                    root_match = re.search(r'root\s+([^;]+);', content)
                    root_path = root_match.group(1).strip() if root_match else "Unknown"
                    server_type = "Static Files"
                    domains.append(filename)
                    domain_types.append("static")
                    domain_configs.append(config_file)
                    domain_roots.append(root_path)
                    domain_proxies.append("")
                    print(f"{len(domains)}) {status} {filename} [{server_type}]")
                    print(f"   Domains: {server_names}")
                    print(f"   Root: {root_path}")
                    print()
                    
            except Exception as e:
                print(f"Error reading {filename}: {e}")
        
        if not domains:
            print("No recognizable server blocks found.")
            return
        
        # Get user selection
        try:
            choice = int(input("Enter number (or 0 to cancel): "))
        except ValueError:
            print("Invalid input. Please enter a number.")
            return
        
        if choice == 0:
            print("Operation cancelled.")
            return
        
        if choice < 1 or choice > len(domains):
            print("Invalid choice.")
            return
        
        selected_index = choice - 1
        selected_domain = domains[selected_index]
        selected_type = domain_types[selected_index]
        selected_config = domain_configs[selected_index]
        selected_root = domain_roots[selected_index]
        selected_proxy = domain_proxies[selected_index]
        
        print(f"Selected: {selected_domain} (Type: {selected_type})")
        
        # Show optimization options based on type
        if selected_type == "static":
            options = self.static_options
            server_type = "static"
        else:
            options = self.reverse_proxy_options
            server_type = "reverse_proxy"
        
        optimization_options = self.interactive_checkbox_selection(
            "🔧 Server Optimization Options" if server_type == "static" else "🔄 Reverse Proxy Optimization Options",
            options,
            selected_domain,
            server_type
        )
        
        # Get currently configured optimizations
        current_optimizations = self.get_current_optimizations(selected_config, selected_type)
        
        # Determine what to add and what to remove
        selected_set = set(optimization_options)
        current_set = set(current_optimizations)
        
        to_add = selected_set - current_set
        to_remove = current_set - selected_set
        
        if to_add or to_remove:
            print("\nUpdating optimizations...")
            if to_add:
                print(f"➕ Adding: {', '.join(to_add)}")
            if to_remove:
                print(f"➖ Removing: {', '.join(to_remove)}")
            
            # Create backup
            backup_file = selected_config.with_suffix(f'.backup.{int(time.time())}')
            # Read original file with proper encoding
            original_content = None
            for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    with open(selected_config, 'r', encoding=encoding) as f:
                        original_content = f.read()
                    break
                except UnicodeDecodeError:
                    continue
            if original_content is None:
                print("❌ Could not read original configuration for backup")
                return
            
            backup_file.write_text(original_content)
            print(f"Backup created: {backup_file}")
            
            # Apply changes
            success = self.update_optimizations_in_config(
                selected_config, list(to_add), list(to_remove), selected_type, selected_root, selected_proxy
            )
            
            if success:
                # Test and reload nginx
                if self.test_and_reload_nginx(f"{selected_type.title()} server block optimized"):
                    pass
                else:
                    print("❌ Configuration test failed. Restoring backup...")
                    backup_content = backup_file.read_text()
                    selected_config.write_text(backup_content)
            else:
                print("❌ Failed to update optimizations. Restoring backup...")
                backup_content = backup_file.read_text()
                selected_config.write_text(backup_content)
        else:
            print("No changes needed - configuration is already up to date.")


    def get_current_optimizations(self, config_file: Path, server_type: str) -> List[str]:
        """Get list of currently configured optimizations"""
        try:
            content, _ = self.read_file_with_encoding(config_file)
            if not content:
                return []
            
            current_optimizations = []
            
            # Check for various optimization types
            if 'add_header Strict-Transport-Security' in content:
                current_optimizations.append('HSTS')
            if 'add_header Content-Security-Policy' in content:
                current_optimizations.append('CSP')
            if 'add_header X-Frame-Options' in content:
                current_optimizations.append('X-Frame-Options')
            if 'add_header X-Content-Type-Options' in content:
                current_optimizations.append('X-Content-Type-Options')
            if 'add_header Referrer-Policy' in content:
                current_optimizations.append('Referrer-Policy')
            if 'add_header Permissions-Policy' in content:
                current_optimizations.append('Permissions-Policy')
            if 'location ~ /\\.(?!well-known)' in content:
                current_optimizations.append('Block-dotfiles')
            if 'listen 443 ssl http2' in content or 'listen 443 quic' in content:
                current_optimizations.append('HTTP/2')
            if 'listen 443 quic' in content:
                current_optimizations.append('HTTP/3')
            if 'ssl_certificate' in content:
                current_optimizations.append('TLS')
            if 'gzip on' in content:
                current_optimizations.append('Gzip')
            if 'brotli on' in content:
                current_optimizations.append('Brotli')
            if 'expires 1y' in content or 'immutable' in content:
                current_optimizations.append('Cache-long-term')
            if 'add_header X-Cache-Status' in content:
                current_optimizations.append('X-Cache-Status')
            
            # Reverse proxy specific
            if server_type == "reverse_proxy":
                if 'upstream' in content:
                    current_optimizations.append('Upstream')
                if 'keepalive' in content:
                    current_optimizations.append('Keepalive')
                if 'max_fails' in content:
                    current_optimizations.append('Health-check')
                if 'proxy_next_upstream' in content:
                    current_optimizations.append('Failover')
                if 'proxy_cache' in content:
                    current_optimizations.append('Cache-HTML')
            
            # Advanced features
            if 'limit_req' in content:
                current_optimizations.append('Rate-limiting')
            if 'limit_conn' in content:
                current_optimizations.append('Connection-limiting')
            if 'request_method !~' in content:
                current_optimizations.append('Block-methods')
            if 'log_format custom' in content:
                current_optimizations.append('Access-logs')
            if 'stub_status' in content:
                current_optimizations.append('stub-status')
            
            return current_optimizations
            
        except Exception as e:
            print(f"❌ Error reading current optimizations: {e}")
            return []

    def remove_optimization_from_config(self, content: str, optimization_name: str, server_type: str) -> str:
        """Remove a specific optimization from configuration content"""
        lines = content.split('\n')
        new_lines = []
        i = 0
        
        while i < len(lines):
            line = lines[i]
            
            # Check if this line contains the optimization we want to remove
            should_remove = False
            
            if optimization_name == 'HSTS' and 'add_header Strict-Transport-Security' in line:
                should_remove = True
            elif optimization_name == 'CSP' and 'add_header Content-Security-Policy' in line:
                should_remove = True
            elif optimization_name == 'X-Frame-Options' and 'add_header X-Frame-Options' in line:
                should_remove = True
            elif optimization_name == 'X-Content-Type-Options' and 'add_header X-Content-Type-Options' in line:
                should_remove = True
            elif optimization_name == 'Referrer-Policy' and 'add_header Referrer-Policy' in line:
                should_remove = True
            elif optimization_name == 'Permissions-Policy' and 'add_header Permissions-Policy' in line:
                should_remove = True
            elif optimization_name == 'X-Cache-Status' and 'add_header X-Cache-Status' in line:
                should_remove = True
            elif optimization_name == 'Block-dotfiles' and 'location ~ /\\.(?!well-known)' in line:
                should_remove = True
            elif optimization_name == 'Gzip' and line.strip().startswith('gzip'):
                should_remove = True
            elif optimization_name == 'Brotli' and line.strip().startswith('brotli'):
                should_remove = True
            elif optimization_name == 'Rate-limiting' and 'limit_req' in line:
                should_remove = True
            elif optimization_name == 'Connection-limiting' and 'limit_conn' in line:
                should_remove = True
            elif optimization_name == 'Block-methods' and 'request_method !~' in line:
                should_remove = True
            elif optimization_name == 'Access-logs' and ('log_format custom' in line or 'access_log' in line):
                should_remove = True
            elif optimization_name == 'stub-status' and 'stub_status' in line:
                should_remove = True
            elif optimization_name == 'Upstream' and line.strip().startswith('upstream'):
                should_remove = True
            elif optimization_name == 'Keepalive' and 'keepalive' in line:
                should_remove = True
            elif optimization_name == 'Health-check' and 'max_fails' in line:
                should_remove = True
            elif optimization_name == 'Failover' and 'proxy_next_upstream' in line:
                should_remove = True
            elif optimization_name == 'Cache-HTML' and 'proxy_cache' in line:
                should_remove = True
            elif optimization_name == 'Cache-long-term' and ('expires 1y' in line or 'immutable' in line):
                should_remove = True
            
            if should_remove:
                # Remove the line and any associated comment lines
                # Look for comment lines before this line
                j = len(new_lines) - 1
                while j >= 0 and new_lines[j].strip().startswith('#'):
                    new_lines.pop()
                    j -= 1
                
                # Skip the current line and any continuation lines
                if optimization_name in ['Block-dotfiles', 'Cache-long-term', 'Rate-limiting', 'Connection-limiting', 'Block-methods', 'Access-logs', 'stub-status', 'Upstream', 'Cache-HTML']:
                    # Multi-line blocks - skip until we find the closing brace
                    brace_count = 0
                    while i < len(lines):
                        current_line = lines[i]
                        brace_count += current_line.count('{')
                        brace_count -= current_line.count('}')
                        i += 1
                        if brace_count == 0:
                            break
                    continue
                else:
                    # Single line - just skip it
                    i += 1
                    continue
            else:
                new_lines.append(line)
                i += 1
        
        return '\n'.join(new_lines)

    def update_optimizations_in_config(self, config_file: Path, to_add: List[str], to_remove: List[str], server_type: str, root_path: str, proxy_pass: str) -> bool:
        """Update optimizations in configuration - add new ones and remove deselected ones"""
        try:
            # Read current content
            content, used_encoding = self.read_file_with_encoding(config_file)
            if not content:
                return False
            
            # Remove optimizations first
            for optimization in to_remove:
                content = self.remove_optimization_from_config(content, optimization, server_type)
                print(f"➖ Removed {optimization}")
            
            # Add new optimizations
            if to_add:
                # Use the existing add_optimizations_to_existing_config logic
                # Create a temporary file with the cleaned content
                temp_file = config_file.with_suffix('.tmp')
                temp_file.write_text(content, encoding=used_encoding)
                
                # Add new optimizations
                success = self.add_optimizations_to_existing_config(
                    temp_file, to_add, server_type, root_path, proxy_pass
                )
                
                if success:
                    # Read the updated content and write to original file
                    updated_content, _ = self.read_file_with_encoding(temp_file)
                    config_file.write_text(updated_content, encoding=used_encoding)
                    temp_file.unlink()  # Remove temp file
                    
                    for optimization in to_add:
                        print(f"➕ Added {optimization}")
                else:
                    temp_file.unlink()  # Remove temp file
                    return False
            else:
                # Just write the cleaned content
                config_file.write_text(content, encoding=used_encoding)
            
            return True
            
        except Exception as e:
            print(f"❌ Error updating optimizations: {e}")
            return False

    def add_optimizations_to_existing_config(self, config_file: Path, options: List[str], server_type: str, root_path: str, proxy_pass: str):
        """Add optimizations to existing nginx configuration"""
        try:
            # Try different encodings to handle various file formats
            content = None
            used_encoding = None
            for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    with open(config_file, 'r', encoding=encoding) as f:
                        content = f.read()
                    used_encoding = encoding
                    break
                except UnicodeDecodeError:
                    continue
            
            if content is None:
                print("❌ Could not decode configuration file with any supported encoding")
                return False
            
            lines = content.split('\n')
            
            # Find the first server block and its closing brace
            server_brace_count = 0
            insert_position = -1
            server_started = False
            first_server_end = -1
            
            for i, line in enumerate(lines):
                stripped = line.strip()
                
                # Look for server block start (more flexible matching)
                if 'server' in stripped and '{' in stripped and not server_started:
                    server_brace_count = stripped.count('{') - stripped.count('}')
                    server_started = True
                    continue
                
                if server_started:
                    # Count braces
                    server_brace_count += stripped.count('{')
                    server_brace_count -= stripped.count('}')
                    
                    # If we're back to 0, we've found the end of the first server block
                    if server_brace_count == 0:
                        first_server_end = i
                        break
            
            # Use the end of the first server block for inserting optimizations
            if first_server_end != -1:
                insert_position = first_server_end
                
                # Check if there are multiple server blocks and warn about malformed config
                remaining_content = '\n'.join(lines[first_server_end+1:])
                if 'server' in remaining_content and '{' in remaining_content:
                    print("⚠️  Warning: Multiple server blocks detected in configuration")
                    print("   This may indicate a malformed configuration file.")
                    print("   Optimizations will be added to the first server block only.")
                    print("   Consider fixing the configuration format manually if needed.")
            
            if insert_position == -1:
                print("❌ Could not find server block structure in configuration")
                print("📋 Configuration content preview:")
                print("-" * 40)
                for i, line in enumerate(lines[:10]):  # Show first 10 lines
                    print(f"{i+1:2d}: {line}")
                if len(lines) > 10:
                    print("...")
                print("-" * 40)
                
                # Try alternative approach - append at the end
                print("🔄 Trying alternative approach: appending at end of file...")
                if lines and lines[-1].strip() == '}':
                    insert_position = len(lines) - 1
                    print("✅ Found closing brace at end of file")
                else:
                    print("❌ No valid closing brace found")
                    return False
            
            # Check nginx features
            nginx_features = self.check_nginx_features()
            
            # Prepare optimizations to add
            optimizations_to_add = []
            
            # Handle listen directives first
            has_http2 = False
            has_http3 = False
            has_tls = False
            
            for option in options:
                if not option or len(option) != 1 or not option.isalpha():
                    continue
                    
                index = ord(option) - ord('a')
                if server_type == "static" and 0 <= index < len(self.static_options):
                    opt_name = self.static_options[index]
                    if opt_name == "HTTP/2":
                        has_http2 = True
                    elif opt_name == "HTTP/3":
                        has_http3 = True
                    elif opt_name == "TLS":
                        has_tls = True
                elif server_type == "reverse_proxy" and 0 <= index < len(self.reverse_proxy_options):
                    opt_name = self.reverse_proxy_options[index]
                    if opt_name == "HTTP/2":
                        has_http2 = True
                    elif opt_name == "HTTP/3":
                        has_http3 = True
                    elif opt_name == "TLS":
                        has_tls = True
            
            # Check if we need to modify listen directives
            current_listen_lines = [line for line in lines if line.strip().startswith('listen')]
            
            # Add/modify listen directives if needed
            if has_http3 and nginx_features['http3'] and nginx_features['quic']:
                if not any('quic' in line for line in current_listen_lines):
                    optimizations_to_add.append("    listen 443 quic reuseport;")
                    if has_tls and not any('ssl http2' in line for line in current_listen_lines):
                        optimizations_to_add.append("    listen 443 ssl http2;")
            elif has_http3:
                print("⚠️  HTTP/3/QUIC not supported. Using HTTP/2 instead.")
                has_http3 = False
                has_http2 = True
                
            if has_http2 and nginx_features['http2']:
                if has_tls and not any('ssl http2' in line for line in current_listen_lines):
                    optimizations_to_add.append("    listen 443 ssl http2;")
            elif has_http2 and not nginx_features['http2']:
                print("⚠️  HTTP/2 not supported. Using HTTP/1.1.")
                has_http2 = False
            
            # Add other optimizations
            for option in options:
                if not option or len(option) != 1 or not option.isalpha():
                    continue
                    
                index = ord(option) - ord('a')
                if server_type == "static" and 0 <= index < len(self.static_options):
                    opt_name = self.static_options[index]
                    self.add_optimization_to_list(optimizations_to_add, opt_name, server_type, "", nginx_features, content)
                elif server_type == "reverse_proxy" and 0 <= index < len(self.reverse_proxy_options):
                    opt_name = self.reverse_proxy_options[index]
                    self.add_optimization_to_list(optimizations_to_add, opt_name, server_type, proxy_pass, nginx_features, content)
            
            # Insert optimizations before the closing brace
            if optimizations_to_add:
                # Add empty line before optimizations if the line before closing brace is not empty
                if insert_position > 0 and lines[insert_position - 1].strip():
                    optimizations_to_add.insert(0, "")
                
                # Insert optimizations
                for i, opt in enumerate(optimizations_to_add):
                    lines.insert(insert_position + i, opt)
                
                # Write the modified configuration using the same encoding
                with open(config_file, 'w', encoding=used_encoding) as f:
                    f.write('\n'.join(lines))
                print(f"✅ Added {len(optimizations_to_add)} optimizations to existing configuration")
                return True
            else:
                print("ℹ️  No new optimizations to add (all selected features are already configured or not supported)")
                return True
                
        except Exception as e:
            print(f"❌ Error adding optimizations: {e}")
            return False

    def is_optimization_already_present(self, optimization_text: str, existing_content: str) -> bool:
        """Check if an optimization is already present in the configuration"""
        if not existing_content:
            return False
        
        # Extract the directive name and value for comparison
        lines = optimization_text.strip().split('\n')
        for line in lines:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
                
            # For add_header directives, check if the header name exists
            if line.startswith('add_header'):
                header_name = line.split()[1] if len(line.split()) > 1 else ""
                if header_name:
                    # Check for exact header name (with quotes)
                    if f'add_header {header_name}' in existing_content:
                        return True
                    # Also check without quotes
                    header_name_no_quotes = header_name.replace('"', "")
                    if f'add_header {header_name_no_quotes}' in existing_content:
                        return True
            
            # For location blocks, check if similar location exists
            elif line.startswith('location'):
                location_pattern = line.split()[1] if len(line.split()) > 1 else ""
                if location_pattern:
                    # Check for exact location pattern
                    if f'location {location_pattern}' in existing_content:
                        return True
                    # Check for similar patterns (handle regex variations)
                    if 'location ~' in existing_content and location_pattern in existing_content:
                        return True
            
            # For gzip directives
            elif line.startswith('gzip'):
                if 'gzip on' in existing_content or 'gzip_comp_level' in existing_content:
                    return True
            
            # For brotli directives
            elif line.startswith('brotli'):
                if 'brotli on' in existing_content or 'brotli_comp_level' in existing_content:
                    return True
            
            # For limit_req directives
            elif line.startswith('limit_req'):
                if 'limit_req' in existing_content:
                    return True
            
            # For limit_conn directives
            elif line.startswith('limit_conn'):
                if 'limit_conn' in existing_content:
                    return True
            
            # For upstream blocks
            elif line.startswith('upstream'):
                if 'upstream' in existing_content:
                    return True
            
            # For proxy directives
            elif line.startswith('proxy_'):
                directive_name = line.split()[0] if line.split() else ""
                if directive_name and directive_name in existing_content:
                    return True
            
            # For other directives, check if the exact line exists (normalized)
            else:
                # Normalize whitespace for comparison
                normalized_line = ' '.join(line.split())
                normalized_content = ' '.join(existing_content.split())
                if normalized_line in normalized_content:
                    return True
        
        return False

    def add_optimization_to_list(self, optimizations_list: List[str], option: str, server_type: str, proxy_pass: str, nginx_features: dict, existing_content: str = ""):
        """Add a single optimization to the list if it's not already present"""
        if server_type == "static":
            optimizations = {
                "HSTS": '    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;',
                "CSP": '    add_header Content-Security-Policy "default-src \'self\'; img-src \'self\' data:; style-src \'self\' \'unsafe-inline\'; script-src \'self\';" always;',
                "X-Frame-Options": '    add_header X-Frame-Options "SAMEORIGIN" always;',
                "X-Content-Type-Options": '    add_header X-Content-Type-Options "nosniff" always;',
                "Referrer-Policy": '    add_header Referrer-Policy "no-referrer-when-downgrade" always;',
                "Permissions-Policy": '    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;',
                "Block-dotfiles": '''    location ~ /\\.(?!well-known) {
        deny all;
        access_log off;
        log_not_found off;
    }''',
                "HTTP/2": '# HTTP/2 is handled in listen directives',
                "HTTP/3": '    add_header Alt-Svc \'h3=":443"; ma=86400\' always;' if nginx_features['http3'] else '# HTTP/3 not supported',
                "TLS": '# TLS certificates will be added via listen directives',
                "Gzip": '''    gzip on;
    gzip_comp_level 5;
    gzip_types text/plain text/css application/json application/javascript application/xml image/svg+xml;''',
                "Brotli": '''    brotli on;
    brotli_comp_level 5;
    brotli_types text/plain text/css application/json application/javascript application/xml image/svg+xml;''' if nginx_features['brotli'] else '# Brotli not supported',
                "Cache-long-term": '''    location ~* \\.(?:css|js|mjs|woff2|svg|ico|gif|jpe?g|png)$ {
        try_files $uri =404;
        expires 1y;
        add_header Cache-Control "public, max-age=31536000, immutable";
        etag on;
    }''',
                "X-Cache-Status": '    add_header X-Cache-Status $upstream_cache_status;',
                "Rate-limiting": '''    limit_req_zone $binary_remote_addr zone=req_limit:10m rate=10r/s;
    location / { 
        limit_req zone=req_limit burst=20 nodelay; 
    }''',
                "Connection-limiting": '''    limit_conn_zone $binary_remote_addr zone=conn_limit:10m;
    location / { 
        limit_conn conn_limit 20; 
    }''',
                "Block-methods": '''    if ($request_method !~ ^(GET|HEAD|POST)$) { 
        return 405; 
    }''',
                "Access-logs": '''    log_format custom '$remote_addr [$time_local] "$request" $status rt=$request_time ua="$http_user_agent"';
    access_log /var/log/nginx/access.log custom;''',
                "stub-status": '''    location /nginx_status {
        stub_status;
        allow 127.0.0.1;
        deny all;
    }'''
            }
        else:  # reverse_proxy
            optimizations = {
                "HSTS": '    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;',
                "CSP": '    add_header Content-Security-Policy "default-src \'self\';" always;',
                "X-Frame-Options": '    add_header X-Frame-Options "SAMEORIGIN" always;',
                "X-Content-Type-Options": '    add_header X-Content-Type-Options "nosniff" always;',
                "Referrer-Policy": '    add_header Referrer-Policy "no-referrer-when-downgrade" always;',
                "Permissions-Policy": '    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;',
                "Block-dotfiles": '''    location ~ /\\.(?!well-known) {
        deny all;
        access_log off;
        log_not_found off;
    }''',
                "HTTP/2": '# HTTP/2 is handled in listen directives',
                "HTTP/3": '# HTTP/3 is handled in listen directives' if nginx_features['http3'] else '# HTTP/3 not supported',
                "TLS": '# TLS certificates will be added via listen directives',
                "Gzip": '    gzip on;\n    gzip_comp_level 5;',
                "Brotli": '    brotli on;' if nginx_features['brotli'] else '# Brotli not supported',
                "Cache-HTML": '''    proxy_cache_path /var/cache/nginx keys_zone=APPCACHE:100m inactive=10m;
    location / {
        proxy_pass http://app;
        proxy_cache APPCACHE;
        proxy_cache_valid 200 10m;
        add_header X-Cache-Status $upstream_cache_status;
    }''',
                "X-Cache-Status": '    add_header X-Cache-Status $upstream_cache_status;',
                "Upstream": f'''    upstream backend_{proxy_pass.replace('http://', '').replace('https://', '').replace('.', '_').replace(':', '_')} {{
        server {proxy_pass.replace('http://', '').replace('https://', '')} max_fails=3 fail_timeout=30s;
        keepalive 32;
    }}''',
                "Health-check": f'''    upstream backend_{proxy_pass.replace('http://', '').replace('https://', '').replace('.', '_').replace(':', '_')} {{
        server {proxy_pass.replace('http://', '').replace('https://', '')} max_fails=3 fail_timeout=30s;
    }}''',
                "Failover": '    proxy_next_upstream error timeout http_502 http_503 http_504;',
                "Keepalive": f'''    upstream backend_{proxy_pass.replace('http://', '').replace('https://', '').replace('.', '_').replace(':', '_')} {{ keepalive 32; }}''',
                "Rate-limiting": '''    limit_req_zone $binary_remote_addr zone=login_limit:10m rate=5r/m;
    location /login { 
        limit_req zone=login_limit burst=10 nodelay; 
        proxy_pass http://app; 
    }''',
                "Connection-limiting": '''    limit_conn_zone $binary_remote_addr zone=perip:10m;
    location /api/ { 
        limit_conn perip 10; 
        proxy_pass http://app; 
    }''',
                "Method-allowlist": '''    location /api/ {
        if ($request_method !~ ^(GET|POST)$) { 
            return 405; 
        }
        proxy_pass http://app;
    }''',
                "Request-timeouts": '''    proxy_connect_timeout 5s;
    proxy_read_timeout 30s;
    proxy_send_timeout 15s;''',
                "Microcaching": '''    proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=microcache:10m inactive=10s;
    map $request_method $skip_cache { 
        default 0; 
        POST 1; 
    }
    location / {
        proxy_pass http://app;
        proxy_cache microcache;
        proxy_cache_valid 200 5s;
        proxy_cache_bypass $skip_cache;
    }''',
                "Multiple-upstreams": f'''    upstream backend_{proxy_pass.replace('http://', '').replace('https://', '').replace('.', '_').replace(':', '_')} {{
        server 127.0.0.1:3000;
        server 127.0.0.1:3001;
    }}''',
                "Circuit-breaker": f'''    upstream backend_{proxy_pass.replace('http://', '').replace('https://', '').replace('.', '_').replace(':', '_')} {{
        server {proxy_pass.replace('http://', '').replace('https://', '')} max_fails=2 fail_timeout=60s;
    }}''',
                "OCSP-stapling": '# OCSP stapling requires SSL certificates'
            }
        
        if option in optimizations and not optimizations[option].startswith('#'):
            # Check if optimization is already present
            if self.is_optimization_already_present(optimizations[option], existing_content):
                print(f"ℹ️  {option} is already configured, skipping...")
            else:
                # Add comment and optimization
                optimizations_list.append("")
                optimizations_list.append(f"    # {option}")
                optimizations_list.append(optimizations[option])
        elif option in optimizations and optimizations[option].startswith('#'):
            print(f"⚠️  {option} not supported by this nginx version or already handled.")

    def generate_optimized_config(self, domain: str, server_type: str, root_path: str, proxy_pass: str, options: List[str]) -> str:
        """Generate optimized nginx configuration"""
        # Validate inputs
        if not domain or not domain.strip():
            raise ValueError("Domain name cannot be empty")
        if server_type not in ["static", "reverse_proxy"]:
            raise ValueError("Server type must be 'static' or 'reverse_proxy'")
        if not options:
            raise ValueError("At least one optimization option must be selected")
        
        config_parts = [f"server {{"]
        
        # Check available nginx features
        nginx_features = self.check_nginx_features()
        
        # Handle listen directives first to avoid duplicates
        has_http2 = False
        has_http3 = False
        has_tls = False
        
        for option in options:
            if not option or len(option) != 1 or not option.isalpha():
                continue  # Skip invalid options
                
            index = ord(option) - ord('a')
            if server_type == "static" and 0 <= index < len(self.static_options):
                opt_name = self.static_options[index]
                if opt_name == "HTTP/2":
                    has_http2 = True
                elif opt_name == "HTTP/3":
                    has_http3 = True
                elif opt_name == "TLS":
                    has_tls = True
            elif server_type == "reverse_proxy" and 0 <= index < len(self.reverse_proxy_options):
                opt_name = self.reverse_proxy_options[index]
                if opt_name == "HTTP/2":
                    has_http2 = True
                elif opt_name == "HTTP/3":
                    has_http3 = True
                elif opt_name == "TLS":
                    has_tls = True
        
        # Add appropriate listen directives based on available features
        if has_http3 and nginx_features['http3'] and nginx_features['quic']:
            config_parts.append("    listen 443 quic reuseport;")
            config_parts.append("    listen 80;")
            if has_tls:
                config_parts.append("    listen 443 ssl http2;")
        elif has_http3:
            # HTTP/3 selected but not supported - fallback to HTTP/2
            print("⚠️  HTTP/3/QUIC not supported by this nginx version. Using HTTP/2 instead.")
            has_http3 = False
            has_http2 = True
            
        if has_http2 and nginx_features['http2']:
            if has_tls:
                config_parts.append("    listen 443 ssl http2;")
            config_parts.append("    listen 80;")
        elif has_http2 and not nginx_features['http2']:
            print("⚠️  HTTP/2 not supported by this nginx version. Using HTTP/1.1.")
            has_http2 = False
            
        if not has_http2 and not has_http3:
            config_parts.append("    listen 80;")
        
        config_parts.append(f"    server_name {domain} www.{domain};")
        
        if server_type == "static":
            config_parts.append(f"    root {root_path};")
            config_parts.append(f"    index index.html index.htm index.php;")
            config_parts.append("")
            config_parts.append("    location / {")
            config_parts.append("        try_files $uri $uri/ =404;")
            config_parts.append("    }")
        else:
            config_parts.append("")
            config_parts.append("    location / {")
            config_parts.append(f"        proxy_pass {proxy_pass};")
            config_parts.append("        proxy_set_header Host $host;")
            config_parts.append("        proxy_set_header X-Real-IP $remote_addr;")
            config_parts.append("        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;")
            config_parts.append("        proxy_set_header X-Forwarded-Proto $scheme;")
            config_parts.append("    }")
        
        # Add optimizations based on selected options
        for option in options:
            if not option or len(option) != 1 or not option.isalpha():
                continue  # Skip invalid options
                
            index = ord(option) - ord('a')
            if server_type == "static" and 0 <= index < len(self.static_options):
                opt_name = self.static_options[index]
                self.add_static_optimization(config_parts, opt_name, domain)
            elif server_type == "reverse_proxy" and 0 <= index < len(self.reverse_proxy_options):
                opt_name = self.reverse_proxy_options[index]
                self.add_reverse_proxy_optimization(config_parts, opt_name, domain, proxy_pass)
        
        config_parts.append("}")
        return "\n".join(config_parts)

    def add_static_optimization(self, config_parts: List[str], option: str, domain: str):
        """Add static file optimization to configuration"""
        # Check nginx features
        nginx_features = self.check_nginx_features()
        
        optimizations = {
            "HSTS": '    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;',
            "CSP": '    add_header Content-Security-Policy "default-src \'self\'; img-src \'self\' data:; style-src \'self\' \'unsafe-inline\'; script-src \'self\';" always;',
            "X-Frame-Options": '    add_header X-Frame-Options "SAMEORIGIN" always;',
            "X-Content-Type-Options": '    add_header X-Content-Type-Options "nosniff" always;',
            "Referrer-Policy": '    add_header Referrer-Policy "no-referrer-when-downgrade" always;',
            "Permissions-Policy": '    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;',
            "Block-dotfiles": '''    location ~ /\\.(?!well-known) {
        deny all;
        access_log off;
        log_not_found off;
    }''',
            "HTTP/2": '# HTTP/2 is handled in listen directives',
            "HTTP/3": '    add_header Alt-Svc \'h3=":443"; ma=86400\' always;' if nginx_features['http3'] else '# HTTP/3 not supported',
            "TLS": f'''    ssl_certificate     /etc/letsencrypt/live/{domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/{domain}/privkey.pem;''',
            "Gzip": '''    gzip on;
    gzip_comp_level 5;
    gzip_types text/plain text/css application/json application/javascript application/xml image/svg+xml;''',
            "Brotli": '''    brotli on;
    brotli_comp_level 5;
    brotli_types text/plain text/css application/json application/javascript application/xml image/svg+xml;''' if nginx_features['brotli'] else '# Brotli not supported',
            "Cache-long-term": '''    location ~* \\.(?:css|js|mjs|woff2|svg|ico|gif|jpe?g|png)$ {
        try_files $uri =404;
        expires 1y;
        add_header Cache-Control "public, max-age=31536000, immutable";
        etag on;
    }''',
            "X-Cache-Status": '    add_header X-Cache-Status $upstream_cache_status;',
            "Rate-limiting": '''    limit_req_zone $binary_remote_addr zone=req_limit:10m rate=10r/s;
    location / { 
        limit_req zone=req_limit burst=20 nodelay; 
    }''',
            "Connection-limiting": '''    limit_conn_zone $binary_remote_addr zone=conn_limit:10m;
    location / { 
        limit_conn conn_limit 20; 
    }''',
            "Block-methods": '''    if ($request_method !~ ^(GET|HEAD|POST)$) { 
        return 405; 
    }''',
            "Access-logs": '''    log_format custom '$remote_addr [$time_local] "$request" $status rt=$request_time ua="$http_user_agent"';
    access_log /var/log/nginx/access.log custom;''',
            "stub-status": '''    location /nginx_status {
        stub_status;
        allow 127.0.0.1;
        deny all;
    }'''
        }
        
        if option in optimizations and not optimizations[option].startswith('#'):
            config_parts.append("")
            config_parts.append(f"    # {option}")
            config_parts.append(optimizations[option])
        elif option in optimizations and optimizations[option].startswith('#'):
            print(f"⚠️  {option} not supported by this nginx version.")

    def add_reverse_proxy_optimization(self, config_parts: List[str], option: str, domain: str, proxy_pass: str):
        """Add reverse proxy optimization to configuration"""
        # Check nginx features
        nginx_features = self.check_nginx_features()
        
        optimizations = {
            "HSTS": '    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;',
            "CSP": '    add_header Content-Security-Policy "default-src \'self\';" always;',
            "X-Frame-Options": '    add_header X-Frame-Options "SAMEORIGIN" always;',
            "X-Content-Type-Options": '    add_header X-Content-Type-Options "nosniff" always;',
            "Referrer-Policy": '    add_header Referrer-Policy "no-referrer-when-downgrade" always;',
            "Permissions-Policy": '    add_header Permissions-Policy "geolocation=(), microphone=(), camera=()" always;',
            "Block-dotfiles": '''    location ~ /\\.(?!well-known) {
        deny all;
        access_log off;
        log_not_found off;
    }''',
            "HTTP/2": '# HTTP/2 is handled in listen directives',
            "HTTP/3": '# HTTP/3 is handled in listen directives' if nginx_features['http3'] else '# HTTP/3 not supported',
            "TLS": f'''    ssl_certificate     /etc/letsencrypt/live/{domain}/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/{domain}/privkey.pem;''',
            "Gzip": '    gzip on;\n    gzip_comp_level 5;',
            "Brotli": '    brotli on;' if nginx_features['brotli'] else '# Brotli not supported',
            "Cache-HTML": '''    proxy_cache_path /var/cache/nginx keys_zone=APPCACHE:100m inactive=10m;
    location / {
        proxy_pass http://app;
        proxy_cache APPCACHE;
        proxy_cache_valid 200 10m;
        add_header X-Cache-Status $upstream_cache_status;
    }''',
            "X-Cache-Status": '    add_header X-Cache-Status $upstream_cache_status;',
            "Upstream": f'''    upstream backend_{domain.replace(".", "_")} {{
        server {proxy_pass.replace("http://", "").replace("https://", "")} max_fails=3 fail_timeout=30s;
        keepalive 32;
    }}''',
            "Health-check": f'''    upstream backend_{domain.replace(".", "_")} {{
        server {proxy_pass.replace("http://", "").replace("https://", "")} max_fails=3 fail_timeout=30s;
    }}''',
            "Failover": '    proxy_next_upstream error timeout http_502 http_503 http_504;',
            "Keepalive": f'''    upstream backend_{domain.replace(".", "_")} {{ 
        keepalive 32; 
    }}''',
            "Rate-limiting": '''    limit_req_zone $binary_remote_addr zone=login_limit:10m rate=5r/m;
    location /login { 
        limit_req zone=login_limit burst=10 nodelay; 
        proxy_pass http://app; 
    }''',
            "Connection-limiting": '''    limit_conn_zone $binary_remote_addr zone=perip:10m;
    location /api/ { 
        limit_conn perip 10; 
        proxy_pass http://app; 
    }''',
            "Method-allowlist": '''    location /api/ {
        if ($request_method !~ ^(GET|POST)$) { 
            return 405; 
        }
        proxy_pass http://app;
    }''',
            "Request-timeouts": '''    proxy_connect_timeout 5s;
    proxy_read_timeout 30s;
    proxy_send_timeout 15s;''',
            "Microcaching": '''    proxy_cache_path /var/cache/nginx levels=1:2 keys_zone=microcache:10m inactive=10s;
    map $request_method $skip_cache { 
        default 0; 
        POST 1; 
    }
    location / {
        proxy_pass http://app;
        proxy_cache microcache;
        proxy_cache_valid 200 5s;
        proxy_cache_bypass $skip_cache;
    }''',
            "Multiple-upstreams": f'''    upstream backend_{domain.replace(".", "_")} {{
        server 127.0.0.1:3000;
        server 127.0.0.1:3001;
    }}''',
            "Circuit-breaker": f'''    upstream backend_{domain.replace(".", "_")} {{
        server {proxy_pass.replace("http://", "").replace("https://", "")} max_fails=2 fail_timeout=60s;
    }}''',
            "OCSP-stapling": f'''    ssl_stapling on;
    ssl_stapling_verify on;
    ssl_trusted_certificate /etc/letsencrypt/live/{domain}/chain.pem;'''
        }
        
        if option in optimizations and not optimizations[option].startswith('#'):
            config_parts.append("")
            config_parts.append(f"    # {option}")
            config_parts.append(optimizations[option])
        elif option in optimizations and optimizations[option].startswith('#'):
            print(f"⚠️  {option} not supported by this nginx version.")

    def setup_ssl(self):
        """Setup SSL with certbot"""
        print("Select a domain for SSL setup:")
        
        config_files = list(Path(self.sites_available).glob("*"))
        if not config_files:
            print("No server blocks found. Please create a server block first.")
            return
        
        # Find enabled domains without SSL
        domains = []
        for config_file in sorted(config_files):
            symlink_path = Path(self.sites_enabled) / config_file.name
            if symlink_path.is_symlink():
                try:
                    with open(config_file, 'r') as f:
                        content = f.read()
                    
                    if '443 ssl' not in content:
                        server_names_match = re.search(r'server_name\s+([^;]+);', content)
                        if server_names_match:
                            domain = server_names_match.group(1).split()[0]
                            domains.append((domain, config_file))
                except (OSError, IOError, PermissionError):
                    continue
        
        if not domains:
            print("No domains without SSL found.")
            return
        
        # Display domains
        for i, (domain, _) in enumerate(domains, 1):
            print(f"{i}) {domain}")
        
        try:
            choice = int(input("Enter number (or 0 to cancel): "))
        except ValueError:
            print("Invalid input.")
            return
        
        if choice == 0:
            print("Operation cancelled.")
            return
        
        if choice < 1 or choice > len(domains):
            print("Invalid choice.")
            return
        
        selected_domain, selected_config = domains[choice - 1]
        
        # Check if www version is in the config
        with open(selected_config, 'r') as f:
            content = f.read()
        
        if f'www.{selected_domain}' in content:
            print(f"Setting up SSL for {selected_domain} and www.{selected_domain}")
            success, _ = self.run_command([
                "certbot", "--nginx", "-d", selected_domain, "-d", f"www.{selected_domain}"
            ], interactive=True)
        else:
            print(f"Setting up SSL for {selected_domain}")
            success, _ = self.run_command(["certbot", "--nginx", "-d", selected_domain], interactive=True)
        
        if success:
            self.test_and_reload_nginx("SSL setup completed")
        else:
            print("SSL setup failed")

    def check_ssl(self):
        """Check SSL certificates"""
        print("SSL Certificates Status:")
        success, output = self.run_command(["certbot", "certificates"])
        if success:
            print(output)
        else:
            print("Failed to check SSL certificates")

    def remove_domain(self):
        """Remove a domain"""
        print("Select a server block to remove:")
        
        config_files = list(Path(self.sites_available).glob("*"))
        if not config_files:
            print("No server blocks found.")
            return
        
        # Filter out backup files
        active_config_files = [f for f in sorted(config_files) if 'backup' not in f.name]
        
        if not active_config_files:
            print("No active server blocks found.")
            return
        
        # Display domains
        for i, config_file in enumerate(active_config_files, 1):
            filename = config_file.name
            symlink_path = Path(self.sites_enabled) / filename
            status = "[ENABLED]" if symlink_path.is_symlink() else "[DISABLED]"
            
            try:
                with open(config_file, 'r') as f:
                    content = f.read()
                server_names_match = re.search(r'server_name\s+([^;]+);', content)
                server_names = server_names_match.group(1).strip() if server_names_match else "No domains found"
                print(f"{i}) {status} {filename}")
                print(f"   Domains: {server_names}")
                print()
            except (OSError, IOError, PermissionError) as e:
                print(f"{i}) {status} {filename}")
                print(f"  Error reading config: {e}")
                print()
        
        try:
            choice = int(input("Enter number (or 0 to cancel): "))
        except ValueError:
            print("Invalid input.")
            return
        
        if choice == 0:
            print("Operation cancelled.")
            return
        
        if choice < 1 or choice > len(active_config_files):
            print("Invalid choice.")
            return
        
        selected_file = active_config_files[choice - 1]
        filename = selected_file.name
        
        # Extract domain names
        try:
            with open(selected_file, 'r') as f:
                content = f.read()
            server_names_match = re.search(r'server_name\s+([^;]+);', content)
            primary_domain = server_names_match.group(1).split()[0] if server_names_match else ""
        except (OSError, IOError, PermissionError):
            primary_domain = ""
        
        print(f"You are about to remove server block: {filename}")
        if primary_domain:
            print(f"Primary domain: {primary_domain}")
        
        confirm = input("Are you sure you want to remove this? (y/n): ").lower()
        if confirm == 'y':
            # Remove from sites-enabled
            symlink_path = Path(self.sites_enabled) / filename
            if symlink_path.is_symlink():
                symlink_path.unlink()
                print("Removed symlink from sites-enabled.")
            
            # Remove from sites-available
            selected_file.unlink()
            print("Removed configuration from sites-available.")
            
            # Check if SSL certificates exist and if other configs use them
            ssl_cert_path = Path(f"/etc/letsencrypt/live/{primary_domain}")
            other_configs_using_ssl = []
            
            if ssl_cert_path.exists():
                # Check if other configurations use the same SSL certificates
                for config_file in Path(self.sites_available).glob("*"):
                    if config_file != selected_file and 'backup' not in config_file.name:
                        try:
                            with open(config_file, 'r') as f:
                                content = f.read()
                            if primary_domain in content and ('ssl_certificate' in content or '443' in content):
                                other_configs_using_ssl.append(config_file.name)
                        except (OSError, IOError, PermissionError):
                            pass
                
                if other_configs_using_ssl:
                    print(f"⚠️  Warning: SSL certificates for {primary_domain} are also used by:")
                    for config in other_configs_using_ssl:
                        print(f"   - {config}")
                    print("SSL certificates will NOT be removed to avoid breaking other configurations.")
                else:
                    remove_ssl = input(f"SSL certificates found for {primary_domain}. Remove them too? (y/n): ").lower()
                    if remove_ssl == 'y':
                        success, output = self.run_command(["certbot", "delete", "--cert-name", primary_domain, "--non-interactive"])
                        if success:
                            print(f"✅ Removed SSL certificates for {primary_domain}.")
                        else:
                            print(f"❌ Failed to remove SSL certificates: {output}")
                            print("You may need to remove them manually.")
            
            # Reload nginx
            if self.test_and_reload_nginx("Server block removed"):
                pass
            else:
                print("Nginx reload failed after removal.")
        else:
            print("Operation cancelled.")

    def edit_domain(self):
        """Edit domain configuration"""
        print("Select a server block to edit:")
        
        config_files = list(Path(self.sites_available).glob("*"))
        if not config_files:
            print("No server blocks found.")
            return
        
        # Display domains (exclude backup files)
        valid_files = []
        for config_file in sorted(config_files):
            if not config_file.name.startswith('.') and 'backup' not in config_file.name:
                valid_files.append(config_file)
        
        if not valid_files:
            print("No server blocks found.")
            return
        
        for i, config_file in enumerate(valid_files, 1):
            filename = config_file.name
            symlink_path = Path(self.sites_enabled) / filename
            status = "[ENABLED]" if symlink_path.is_symlink() else "[DISABLED]"
            
            try:
                with open(config_file, 'r') as f:
                    content = f.read()
                server_names_match = re.search(r'server_name\s+([^;]+);', content)
                server_names = server_names_match.group(1).strip() if server_names_match else "No domains found"
                print(f"{i}) {status} {filename}")
                print(f"   Domains: {server_names}")
                print()
            except (OSError, IOError, PermissionError) as e:
                print(f"{i}) {status} {filename}")
                print(f"  Error reading config: {e}")
                print()
        
        try:
            choice = int(input("Enter number (or 0 to cancel): "))
        except ValueError:
            print("Invalid input.")
            return
        
        if choice == 0:
            print("Operation cancelled.")
            return
        
        if choice < 1 or choice > len(valid_files):
            print("Invalid choice.")
            return
        
        selected_file = valid_files[choice - 1]
        print(f"Opening {selected_file.name} for editing...")
        print(f"File path: {selected_file}")
        
        # Check which editors are available
        editors = ["nano", "vim", "vi", "emacs"]
        available_editors = [editor for editor in editors if self.check_editor_available(editor)]
        
        if not available_editors:
            print("❌ No suitable editor found on the system.")
            print("Please install one of the following editors:")
            print("• nano: sudo apt install nano (Ubuntu/Debian) or sudo yum install nano (CentOS/RHEL)")
            print("• vim: sudo apt install vim (Ubuntu/Debian) or sudo yum install vim (CentOS/RHEL)")
            print("• Or set EDITOR environment variable: export EDITOR=/path/to/your/editor")
            return
        
        print(f"Available editors: {', '.join(available_editors)}")
        
        # Try to use the first available editor
        editor = available_editors[0]
        print(f"Using {editor} to edit the file...")
        
        # Run the editor in interactive mode
        try:
            import subprocess
            import os
            
            # Ensure we're in the right environment for the editor
            env = os.environ.copy()
            env['TERM'] = os.environ.get('TERM', 'xterm-256color')
            
            print(f"Launching {editor}...")
            result = subprocess.run([editor, str(selected_file)], 
                                  env=env,
                                  check=False)
            editor_success = result.returncode == 0
            
            if result.returncode == 0:
                print(f"✅ {editor} completed successfully")
            else:
                print(f"⚠️  {editor} exited with code {result.returncode}")
                
        except FileNotFoundError:
            print(f"❌ Editor {editor} not found. Please install it or try another editor.")
            editor_success = False
        except PermissionError:
            print(f"❌ Permission denied to run {editor}. Please check permissions.")
            editor_success = False
        except Exception as e:
            print(f"❌ Error running {editor}: {e}")
            print("🔄 Trying alternative method...")
            
            # Fallback: try using os.system
            try:
                import os
                cmd = f"{editor} {selected_file}"
                exit_code = os.system(cmd)
                editor_success = exit_code == 0
                if editor_success:
                    print(f"✅ {editor} completed successfully (fallback method)")
                else:
                    print(f"⚠️  {editor} exited with code {exit_code >> 8} (fallback method)")
            except Exception as fallback_error:
                print(f"❌ Fallback method also failed: {fallback_error}")
                editor_success = False
        
        if editor_success:
            print(f"Editor {editor} completed. Testing nginx configuration...")
            if self.test_and_reload_nginx("Configuration updated"):
                print("✅ Configuration updated successfully!")
            else:
                print("❌ Configuration test failed!")
                edit_again = input("Would you like to edit the file again? (y/n): ").lower()
                if edit_again == 'y':
                    self.edit_domain()  # Recursive call to edit again
        else:
            print(f"❌ Editor {editor} failed to complete successfully.")
            print("The file may not have been saved properly.")

    def create_server_block(self):
        """Create a server block with type selection"""
        print("Choose server block type:")
        print("1) Static File Server")
        print("2) Reverse Proxy")
        print("0) Cancel")
        
        try:
            server_type = int(input("Enter your choice: "))
        except ValueError:
            print("Invalid input.")
            return
        
        if server_type == 1:
            self.create_static_server_block()
        elif server_type == 2:
            self.create_reverse_proxy_server_block()
        elif server_type == 0:
            print("Operation cancelled.")
        else:
            print("Invalid choice.")



    def main_menu(self):
        """Main application menu"""
        while True:
            self.clear_screen()
            self.check_nginx_status()
            self.show_banner()
            
            print("1) Create a Server Block")
            print("2) SSL with Certbot")
            print("3) Check SSL certificates")
            print("4) List available domains")
            print("5) Remove domain")
            print("6) Edit domain configuration")
            print("7) Modify Blocks (Optimize)")
            print("0) Exit")
            print("------------------------------------")
            
            try:
                option = int(input("Choose an option: "))
            except ValueError:
                print("Invalid option")
                input("Press Enter to continue...")
                continue
            
            if option == 1:
                confirm = input("Create a Server Block (y/n)? ").lower()
                if confirm == 'y':
                    self.create_server_block()
                input("Press Enter to continue...")
            elif option == 2:
                self.setup_ssl()
                input("Press Enter to continue...")
            elif option == 3:
                self.check_ssl()
                input("Press Enter to continue...")
            elif option == 4:
                self.list_domains()
                input("Press Enter to continue...")
            elif option == 5:
                self.remove_domain()
                input("Press Enter to continue...")
            elif option == 6:
                self.edit_domain()
                input("Press Enter to continue...")
            elif option == 7:
                self.modify_blocks()
                input("Press Enter to continue...")
            elif option == 0:
                print("Exiting...")
                break
            else:
                print("Invalid option")
                input("Press Enter to continue...")

def main():
    """Main entry point"""
    if os.geteuid() != 0:
        print("This script must be run as root (use sudo)")
        sys.exit(1)
    
    manager = NginxManager()
    if not manager.ensure_dependencies():
        sys.exit(1)
    try:
        manager.main_menu()
    except KeyboardInterrupt:
        print("\nExiting...")
        sys.exit(0)

if __name__ == "__main__":
    main()
