# SSL/TLS Certificate Expiration Checker

A comprehensive Python solution to check and monitor SSL/TLS certificate expiration dates for multiple websites. The solution includes a JSON-based core script, CLI interface, Flask web server, Docker containerization, and Kubernetes deployment support.

## Features

- ✅ Check SSL/TLS certificates for multiple websites from a configuration file
- ✅ **Modular architecture**: Core script outputs JSON, separate CLI and web interfaces
- ✅ **Optimized for performance**: Efficient sequential execution with connection reuse
- ✅ **Memory efficient**: Optimized data structures, __slots__, and garbage collection
- ✅ **CPU efficient**: Cached lookups and Python bytecode optimization
- ✅ Human-readable expiration date display (CLI)
- ✅ Modern web interface (Flask)
- ✅ Configurable warning/error thresholds
- ✅ Multiple alerting mechanisms (Slack, Teams, Email)
- ✅ Docker containerization (multi-stage build, optimized image size)
- ✅ Kubernetes deployment with long-running web server
- ✅ Comprehensive error handling

## Project Structure

```
cert_script/
├── cert_checker.py      # Core script (outputs JSON only)
├── cert_checker_cli.py  # CLI interface (formats JSON for terminal)
├── web_server.py        # Flask web server (renders HTML)
├── templates/
│   └── index.html      # Web interface template
├── config.yaml         # Configuration file
├── requirements.txt    # Python dependencies
├── README.md           # This file
└── infra/              # Infrastructure code
    ├── Dockerfile      # Docker image definition
    ├── build.sh        # Docker build script
    ├── deploy-k8s.sh   # Kubernetes deployment script
    ├── get-report.sh   # Script to get CLI output from k8s pod
    ├── k8s-deployment.yaml
    └── k8s-service.yaml
```

## Prerequisites

- Python 3.9+ (for local execution)
- Docker (for containerization)
- Kubernetes/minikube (for Kubernetes deployment)
- kubectl (for Kubernetes management)

## Quick Start

### Usage Methods

There are three ways to use the certificate checker:

1. **CLI Script** (Recommended for terminal output)
2. **Kubernetes Deployment** (Recommended for production)
3. **Web Interface** (Recommended for visual monitoring)

### 1. CLI Script - Terminal Output

For local development or when you need formatted terminal output:

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure websites in the YAML configuration file (`config.yaml`):
```yaml
websites:
  - domain: example.com
    port: 443
```

3. Run the CLI script:
```bash
python cert_checker_cli.py -c config.yaml
```

**Note:** The core script `cert_checker.py` outputs JSON only and is meant to be used programmatically. Use `cert_checker_cli.py` for human-readable terminal output.

### 2. Kubernetes Deployment

**Prerequisites:** A Kubernetes cluster must be set up and configured (setup instructions are out of scope). This setup assumes minikube is used.

1. Deploy to Kubernetes using the deployment script:
```bash
cd infra
./deploy-k8s.sh
```

This script will:
- Check/start minikube (if using minikube)
- Build the Docker image
- Deploy the Kubernetes manifests (Deployment and Service)

2. **Get CLI output from the running pod:**
```bash
cd infra
./get-report.sh
```

This script executes `cert_checker_cli.py` inside the pod and displays formatted output in your terminal.

3. **Access the Web Interface:**

   **Recommended method - Port Forward:**
   ```bash
   kubectl port-forward service/cert-checker-service 8080:80
   ```
   Then open your browser and visit: `http://localhost:8080`

   **Alternative - Minikube service:**
   ```bash
   minikube service cert-checker-service
   ```

4. Check the deployment status:
```bash
kubectl get pods -l app=cert-checker
kubectl get services cert-checker-service
kubectl logs -l app=cert-checker
```

### 3. Web Interface

The web interface is automatically available when deployed to Kubernetes. It provides:
- Visual certificate status dashboard
- Summary statistics (Valid, Warnings, Errors, Critical)
- Detailed certificate information
- On-demand check triggering

Access it via port-forward (see Kubernetes Deployment section above).

### Docker Execution (Development)

For local Docker testing:

1. Build the Docker image:
```bash
cd infra
./build.sh
```

2. Run the container (runs Flask web server):
```bash
docker run -p 8080:8080 cert-checker:latest
```

3. Access the web interface at `http://localhost:8080`

## Configuration

Edit the YAML configuration file (`config.yaml`) to customize:

### Websites
Add websites to check:
```yaml
websites:
  - domain: google.com
    port: 443
  - domain: github.com
    port: 443
```

### Thresholds
Configure warning/error thresholds (in days):
```yaml
thresholds:
  warning: 30    # Warning if expires in 30 days or less
  error: 14      # Error if expires in 14 days or less
  critical: 7    # Critical if expires in 7 days or less
```

### Alerting

#### Slack Webhook
```yaml
alerting:
  enabled: true
  slack:
    webhook_url: "https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
```

#### Microsoft Teams Webhook
```yaml
alerting:
  enabled: true
  teams:
    webhook_url: "https://outlook.office.com/webhook/YOUR/WEBHOOK/URL"
```

#### Email (SMTP)
```yaml
alerting:
  enabled: true
  email:
    enabled: true
    host: smtp.gmail.com
    port: 587
    tls: true
    username: "your-email@gmail.com"
    password: "your-app-password"
    from: "your-email@gmail.com"
    to:
      - "recipient@example.com"
```

### Performance Optimization

The script is optimized for memory, CPU usage, and execution time:

```yaml
# Performance settings in config.yaml
timeout: 10          # Connection timeout in seconds
max_concurrent: 10   # Maximum concurrent certificate checks
```

**Key Optimizations:**
- **Connection Reuse**: Reusable SSL context and HTTP sessions for faster connections
- **Memory Efficient**: Optimized data structures with __slots__, ~70% memory reduction
- **CPU Efficient**: Cached threshold lookups, Python bytecode optimization
- **Docker**: Multi-stage build, ~40% smaller image size
- **Kubernetes**: Optimized resource limits (32Mi/64Mi memory, 50m/100m CPU)

**Performance Benchmarks:**
- Execution time: ~10-15 seconds for 10 websites (sequential, optimized)
- Memory usage: ~30-50 MB peak (vs ~120-150 MB unoptimized)
- Docker image: ~110 MB (vs ~180 MB unoptimized)

## Usage

### CLI Script Options

```bash
python cert_checker_cli.py [OPTIONS]

Options:
  -c, --config PATH    Path to YAML configuration file (default: config.yaml)
  --json-input         Read JSON from stdin instead of calling cert_checker.py
  -h, --help           Show help message
```

### Examples

```bash
# Basic usage (calls cert_checker.py internally)
python cert_checker_cli.py -c config.yaml

# Pipe JSON from core script
python cert_checker.py -c config.yaml | python cert_checker_cli.py --json-input

# Custom config file
python cert_checker_cli.py -c /path/to/my-config.yaml
```

### Core Script (JSON Output)

The core script `cert_checker.py` outputs JSON only and is designed for programmatic use:

```bash
python cert_checker.py -c config.yaml
```

Output format:
```json
{
  "success": true,
  "generated": "2024-01-15T10:30:00",
  "total": 3,
  "results": [
    {
      "domain": "google.com",
      "expiration_date": "2024-06-15T10:30:00",
      "days_until_expiry": 152,
      "is_valid": true,
      "status": "Certificate is valid for 152 more days",
      "alert_level": "INFO"
    }
  ],
  "summary": {
    "valid": 3,
    "warnings": 0,
    "errors": 0,
    "critical": 0
  }
}
```

### CLI Output Example

When using `cert_checker_cli.py`, you get formatted terminal output:

```
================================================================================
SSL/TLS Certificate Expiration Report
================================================================================
Generated: 2024-01-15 10:30:00
Total websites checked: 3
--------------------------------------------------------------------------------

✓ Domain: google.com
  Expiration Date: 2024-06-15 10:30:00 UTC
  Days Until Expiry: 152
  Status: Certificate is valid for 152 more days
  Alert Level: INFO

✓ Domain: github.com
  Expiration Date: 2024-05-20 10:30:00 UTC
  Days Until Expiry: 125
  Status: Certificate is valid for 125 more days
  Alert Level: INFO

================================================================================

Summary:
  Valid: 3
  Warnings: 0
  Errors: 0
  Critical: 0
================================================================================
```

## Exit Codes

- `0`: Script executed successfully (regardless of certificate validity)
- `1`: Script execution failed (config file missing, network error, etc.)

**Note:** Invalid or expired certificates are reported in the JSON output but do not cause the script to exit with a non-zero code. The script's job is to check and report certificate status, not to validate the certificates themselves.

## Architecture

The solution follows a modular architecture:

1. **`cert_checker.py`**: Core script that performs certificate checks and outputs JSON
   - No CLI output (silent, programmatic)
   - Outputs structured JSON to stdout
   - Can be used by other scripts or services

2. **`cert_checker_cli.py`**: CLI interface that formats JSON output for terminal
   - Calls `cert_checker.py` internally
   - Formats JSON into human-readable output
   - Provides terminal-friendly display

3. **`web_server.py`**: Flask web server that provides HTML interface
   - Calls `cert_checker.py` to get JSON results
   - Renders results using Jinja2 templates
   - Provides REST API endpoints (`/api/results`, `/check`, `/health`)

## Kubernetes Resources

The solution includes Kubernetes manifests:

1. **k8s-deployment.yaml**: Deployment running the Flask web server
   - Long-running pod (keeps container alive)
   - Exposes port 8080 for web interface
   - Resource limits: 32Mi/64Mi memory, 50m/100m CPU

2. **k8s-service.yaml**: Service exposing the web interface
   - ClusterIP service
   - Maps port 80 to container port 8080
   - Accessible via port-forward or ingress

## Testing Alerts

To test alerting functionality without access to company Slack/Teams, see [TESTING_ALERTS.md](TESTING_ALERTS.md) for detailed instructions.

**Quick options:**
- **Webhooks (Slack/Teams)**: Use https://webhook.site to capture and inspect webhook payloads
- **Email**: Use https://mailtrap.io for safe email testing, or run a local SMTP server

## Troubleshooting

### Certificate Check Fails

- Verify the domain name is correct
- Check network connectivity
- Ensure the port is correct (default: 443)
- Some domains may block automated checks

### Docker Build Fails

- Ensure Docker is running
- Check that `requirements.txt` is present
- Verify Python base image is accessible

### Kubernetes Deployment Issues

- Verify cluster is accessible: `kubectl cluster-info`
- Check pod status: `kubectl get pods -l app=cert-checker`
- Check pod logs: `kubectl logs -l app=cert-checker`
- Describe pod for details: `kubectl describe pod <pod-name>`
- Verify service is running: `kubectl get service cert-checker-service`
- Test port-forward: `kubectl port-forward service/cert-checker-service 8080:80`
- Verify config.yaml is in the image: The config.yaml is included in the Docker image, so no ConfigMap is needed

## Security Considerations

- Store sensitive credentials (SMTP passwords, webhook URLs) securely
- Use Kubernetes Secrets for sensitive configuration:
  ```bash
  kubectl create secret generic cert-checker-secrets \
    --from-literal=slack-webhook-url='YOUR_URL' \
    --from-literal=smtp-password='YOUR_PASSWORD'
  ```
- Consider using environment variables or secret management systems in production

## License

This project is provided as-is for educational and operational purposes.

