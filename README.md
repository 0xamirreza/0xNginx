# 0xNginx Management Tool

A powerful Python script for managing Nginx server blocks with an interactive menu system and advanced optimization features.

## ✨ Features

- 🔧 **Server Block Management**: Create, list, edit, and remove Nginx server blocks
- 🌐 **Static File Server**: Configure Nginx for serving static files
- 🔄 **Reverse Proxy**: Set up reverse proxy configurations
- 🔒 **SSL Support**: Automated SSL certificate setup with Certbot
- 📋 **Domain Management**: List and manage all configured domains
- ⚡ **Live Configuration**: Test and reload Nginx configurations
- 🚀 **Advanced Optimization**: Interactive optimization system with 20+ features
- 🎯 **Smart Detection**: Automatically detects existing optimizations
- 🔄 **Add/Remove Optimizations**: Dynamically add or remove features
- 💾 **Persistent Settings**: Remembers your optimization preferences
- 🛡️ **Backup System**: Automatic backups before making changes
- 🧰 **Auto Dependency Setup**: Ensures required packages are installed before launch

## 🚀 New Features

### Interactive Optimization System
- **Smart Checkbox Interface**: Navigate with arrow keys, select with spacebar
- **Category-based Organization**: Security, Performance, and Advanced features
- **Real-time Detection**: Shows currently configured optimizations
- **Dynamic Updates**: Add new features or remove existing ones
- **Persistent Memory**: Remembers your previous selections

### Automatic Dependency Setup
- **Package Checks**: Verifies `nginx`, `certbot`, and the nginx Certbot plugin
- **One-click Install**: Runs `apt-get update` and installs missing packages automatically
- **Guided Errors**: Prints manual installation instructions if `apt-get` is unavailable

### Improved Certbot Integration
- **Interactive Prompts**: Runs Certbot in interactive mode so its menu appears correctly
- **Fallback Handling**: Keeps previous behavior when packages already exist

## 🧪 Tested On

- 🟠 **Ubuntu** 22.04 LTS & 24.04 LTS
- 🔷 **Debian** 12 (Bookworm)

### Optimization Categories

#### 🔒 Security Features
- HSTS (HTTP Strict Transport Security)
- CSP (Content Security Policy)
- X-Frame-Options, X-Content-Type-Options
- Referrer-Policy, Permissions-Policy
- Block hidden files (.htaccess, .env, etc.)

#### ⚡ Performance Features
- HTTP/2 and HTTP/3 support
- TLS optimization
- Gzip and Brotli compression
- Long-term caching for static assets
- Cache status headers

#### 🛡️ Advanced Features
- Rate limiting and connection limiting
- HTTP method restrictions
- Custom access logs
- Nginx status monitoring
- Upstream load balancing (reverse proxy)
- Health checks and failover

## 📦 Installation

1. Clone this repository:
```bash
git clone https://github.com/0xamirreza/0xnginx.git
cd 0xnginx
```

2. Make the script executable:
```bash
chmod +x main.py
```

3. Run the script (requires root privileges):
```bash
sudo python3 main.py
or
sudo ./main.py
```

## 🎮 Usage

The script provides an interactive menu with the following options:

### 1. Create a Server Block
- **Choose server type**: Static File Server or Reverse Proxy
- **Static files**: Specify domain and file path
- **Reverse proxy**: Specify domain and proxy target
- **Clean defaults**: Minimal configuration without unnecessary headers

### 2. SSL with Certbot
- Automated SSL certificate setup
- Supports both single domain and www subdomain
- Automatic nginx configuration updates

### 3. Check SSL certificates
- View certificate status and expiration
- Check certificate validity

### 4. List available domains
- Show all configured domains with details
- Display server type (Static/Reverse Proxy)
- Show optimization status
- Filter out backup files

### 5. Remove domain
- Delete server blocks and optionally SSL certificates
- Smart SSL cleanup (checks for other domains using same certs)
- Automatic backup before removal

### 6. Edit domain configuration
- Open configuration files in your preferred editor
- Supports nano, vim, vi, emacs
- Automatic nginx testing after edits

### 7. Modify Blocks (Optimize)
- **Interactive optimization interface**
- **Smart detection** of current optimizations
- **Add/remove features** dynamically
- **Category-based organization**
- **Persistent settings** storage

## 🔧 Server Block Types

### Static File Server
Clean, minimal configuration for serving static files:
```nginx
server {
    listen 80;
    server_name example.com www.example.com;
    root /var/www/example.com;
    index index.html index.htm index.php;

    location / {
        try_files $uri $uri/ =404;
    }
}
```

### Reverse Proxy
Minimal reverse proxy setup:
```nginx
server {
    listen 80;
    server_name example.com www.example.com;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 🛠️ Technical Features

### Smart Optimization System
- **Duplicate Prevention**: Won't add optimizations that already exist
- **Intelligent Removal**: Properly removes deselected optimizations
- **Multi-line Support**: Handles complex blocks (location, upstream, etc.)
- **Comment Cleanup**: Removes associated comments when removing features

### Robust File Handling
- **Multi-encoding Support**: Handles UTF-8, Latin-1, CP1252, ISO-8859-1
- **Backup System**: Automatic backups before any changes
- **Error Recovery**: Restores backups if configuration tests fail
- **Unicode Support**: Proper handling of international characters

### Advanced Terminal Interface
- **Arrow Key Navigation**: Smooth navigation through options
- **Spacebar Selection**: Easy selection/deselection
- **Visual Feedback**: Clear indication of current selections
- **Category Grouping**: Organized by Security, Performance, Advanced

## 📋 Requirements

- **Python 3.6+**
- **Nginx** installed and running
- **Root/sudo privileges**
- **Certbot** (for SSL functionality)
- **Terminal** with arrow key support
- **apt-get** (Debian/Ubuntu based systems) for automatic dependency installation
- **Debian-based OS** (tested on Ubuntu 22.04/24.04 and Debian 12)

> ℹ️ The script will attempt to install missing dependencies using `apt-get install nginx certbot python3-certbot-nginx`. Run it with `sudo` privileges so these steps can succeed.

## 🔧 Dependencies

The script uses only Python standard library modules:
- `pathlib` - File system operations
- `subprocess` - Running system commands
- `termios` & `tty` - Advanced terminal input
- `time` - Timestamp generation
- `shutil` - File operations
- `re` - Regular expressions

## 📁 File Structure

```
0xnginx/
├── 0xnginx.py          # Main script
├── README.md           # This file
└── /root/.0xnginx/     # Settings storage (created automatically)
    └── [domain].settings # Per-domain optimization preferences
```

## 🎯 Use Cases

### Web Developers
- Quick setup of development environments
- Easy SSL certificate management
- Performance optimization for production

### System Administrators
- Bulk server block management
- Automated optimization deployment
- Consistent nginx configurations

### DevOps Engineers
- Infrastructure as code approach
- Reproducible server configurations
- Easy scaling and maintenance

## 🚀 Getting Started

1. **Run the script**: `sudo python3 main.py`
2. **Create a server block**: Choose option 1, select type, enter details
3. **Add SSL**: Use option 2 for automatic certificate setup
4. **Optimize**: Use option 7 to add performance and security features
5. **Manage**: Use options 4-6 to list, edit, or remove domains

## 🔒 Security Features

- **Automatic backup** before any changes
- **Configuration testing** before applying changes
- **SSL certificate validation**
- **Hidden file protection**
- **Rate limiting** and **DDoS protection**
- **Security headers** (HSTS, CSP, etc.)

## ⚡ Performance Features

- **HTTP/2 and HTTP/3** support
- **Compression** (Gzip, Brotli)
- **Caching** strategies
- **Connection optimization**
- **Load balancing** (reverse proxy)

## 🐛 Troubleshooting

### Common Issues
- **Permission denied**: Run with `sudo`
- **Nginx not found**: Install nginx first
- **Certbot errors**: Check domain DNS and firewall
- **Configuration errors**: Check nginx logs

### Debug Mode
The script provides detailed error messages and automatic backup restoration.

## 👨‍💻 Author

**0xamirreza** - Amirreza Sedighi

## 📄 License

This project is open source and available under the [MIT License](LICENSE).

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

### Development Setup
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📞 Support

If you encounter any issues or have questions:
- **Open an issue** on GitHub
- **Check the troubleshooting** section
- **Review the error messages** for guidance

## 🎉 Changelog

### v2.5.3 (Current)
- ✅ Automatic dependency installation (`apt-get`) and dependency checks
- ✅ Certbot runs in interactive mode so prompts are visible
- ✅ General stability improvements and documentation updates

### v2.0.0
- ✅ Complete Python rewrite from bash
- ✅ Interactive optimization system
- ✅ Smart duplicate detection
- ✅ Add/remove optimization features
- ✅ Persistent settings storage
- ✅ Enhanced error handling
- ✅ Multi-encoding file support
- ✅ Clean default configurations

### v1.0.0
- ✅ Basic server block management
- ✅ SSL certificate setup
- ✅ Domain listing and editing
- ✅ Bash-based implementation

---

**Made with ❤️ by 0xamirreza**
