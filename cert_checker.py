#!/usr/bin/env python3
"""
SSL/TLS Certificate Expiration Checker

This script checks the expiration dates of SSL/TLS certificates for a set of websites
defined in a configuration file. It provides warnings and errors based on configurable
thresholds and supports alerting via email, Slack, and Teams webhooks.
"""

import ssl
import socket
import yaml
import sys
import argparse
import logging
import json
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import requests
from dataclasses import dataclass
from enum import Enum


class AlertLevel(Enum):
    """Alert severity levels"""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class CertificateInfo:
    """Certificate information structure"""
    domain: str
    expiration_date: datetime
    days_until_expiry: int
    is_valid: bool
    status: str
    alert_level: AlertLevel


class CertificateChecker:
    """Main class for checking SSL/TLS certificates"""
    
    def __init__(self, config_path: str):
        """Initialize the certificate checker with configuration"""
        self.config = self._load_config(config_path)
        self.setup_logging()
        self.results: List[CertificateInfo] = []
        
    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file"""
        config_file = Path(config_path)
        
        if not config_file.exists():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        
        with open(config_file, 'r') as f:
            return yaml.safe_load(f)
    
    def setup_logging(self):
        """Setup logging configuration"""
        log_level = self.config.get('logging', {}).get('level', 'INFO')
        # Suppress logging output to stderr - this script is meant to be used programmatically
        # Only output JSON to stdout, no logging to console
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(getattr(logging, log_level.upper()))
        # Remove any existing handlers and add NullHandler to suppress output
        self.logger.handlers = []
        self.logger.addHandler(logging.NullHandler())
        # Prevent propagation to root logger
        self.logger.propagate = False
    
    def get_certificate_info(self, hostname: str, port: int = 443, timeout: int = 10) -> Optional[Dict]:
        """
        Retrieve SSL/TLS certificate information from a hostname
        
        Args:
            hostname: The domain name to check
            port: The port number (default: 443)
            timeout: Connection timeout in seconds
            
        Returns:
            Dictionary containing certificate information or None if error
        """
        try:
            context = ssl.create_default_context()
            with socket.create_connection((hostname, port), timeout=timeout) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    cert = ssock.getpeercert()
                    
                    # Parse expiration date
                    expiration_str = cert.get('notAfter')
                    expiration_date = datetime.strptime(expiration_str, '%b %d %H:%M:%S %Y %Z')
                    
                    days_until_expiry = (expiration_date - datetime.now()).days
                    
                    return {
                        'expiration_date': expiration_date,
                        'days_until_expiry': days_until_expiry,
                        'subject': dict(x[0] for x in cert.get('subject', [])),
                        'issuer': dict(x[0] for x in cert.get('issuer', [])),
                        'serial_number': cert.get('serialNumber'),
                        'version': cert.get('version')
                    }
        except socket.gaierror as e:
            self.logger.error(f"DNS resolution failed for {hostname}: {e}")
            return None
        except socket.timeout:
            self.logger.error(f"Connection timeout for {hostname}")
            return None
        except ssl.SSLError as e:
            self.logger.error(f"SSL error for {hostname}: {e}")
            return None
        except Exception as e:
            self.logger.error(f"Unexpected error checking {hostname}: {e}")
            return None
    
    def determine_alert_level(self, days_until_expiry: int) -> Tuple[AlertLevel, str]:
        """
        Determine alert level based on days until expiration and thresholds
        
        Args:
            days_until_expiry: Number of days until certificate expires
            
        Returns:
            Tuple of (AlertLevel, status_message)
        """
        thresholds = self.config.get('thresholds', {})
        critical_days = thresholds.get('critical', 7)
        warning_days = thresholds.get('warning', 30)
        error_days = thresholds.get('error', 14)
        
        if days_until_expiry < 0:
            return AlertLevel.CRITICAL, "Certificate has EXPIRED"
        elif days_until_expiry <= critical_days:
            return AlertLevel.CRITICAL, f"Certificate expires in {days_until_expiry} days (CRITICAL)"
        elif days_until_expiry <= error_days:
            return AlertLevel.ERROR, f"Certificate expires in {days_until_expiry} days (ERROR)"
        elif days_until_expiry <= warning_days:
            return AlertLevel.WARNING, f"Certificate expires in {days_until_expiry} days (WARNING)"
        else:
            return AlertLevel.INFO, f"Certificate is valid for {days_until_expiry} more days"
    
    def check_certificate(self, domain: str, port: int = 443) -> CertificateInfo:
        """
        Check a single domain's certificate
        
        Args:
            domain: Domain name to check
            port: Port number (default: 443)
            
        Returns:
            CertificateInfo object
        """
        self.logger.info(f"Checking certificate for {domain}:{port}")
        
        cert_info = self.get_certificate_info(domain, port)
        
        if cert_info is None:
            return CertificateInfo(
                domain=domain,
                expiration_date=datetime.min,
                days_until_expiry=-1,
                is_valid=False,
                status="Failed to retrieve certificate",
                alert_level=AlertLevel.ERROR
            )
        
        alert_level, status = self.determine_alert_level(cert_info['days_until_expiry'])
        
        return CertificateInfo(
            domain=domain,
            expiration_date=cert_info['expiration_date'],
            days_until_expiry=cert_info['days_until_expiry'],
            is_valid=cert_info['days_until_expiry'] > 0,
            status=status,
            alert_level=alert_level
        )
    
    def check_all_certificates(self):
        """Check all certificates defined in the configuration"""
        websites = self.config.get('websites', [])
        
        if not websites:
            self.logger.warning("No websites defined in configuration")
            return
        
        self.logger.info(f"Checking {len(websites)} website(s)...")
        
        for site in websites:
            domain = site.get('domain') or site.get('hostname')
            port = site.get('port', 443)
            
            if not domain:
                self.logger.warning(f"Invalid website entry: {site}")
                continue
            
            result = self.check_certificate(domain, port)
            self.results.append(result)
    
    def send_slack_alert(self, message: str, webhook_url: str):
        """Send alert to Slack via webhook"""
        try:
            payload = {
                "text": message,
                "username": "SSL Certificate Checker"
            }
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            self.logger.info("Slack alert sent successfully")
        except Exception as e:
            self.logger.error(f"Failed to send Slack alert: {e}")
    
    def send_teams_alert(self, message: str, webhook_url: str):
        """Send alert to Microsoft Teams via webhook"""
        try:
            payload = {
                "@type": "MessageCard",
                "@context": "https://schema.org/extensions",
                "summary": "SSL Certificate Alert",
                "title": "SSL Certificate Expiration Alert",
                "text": message
            }
            response = requests.post(webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            self.logger.info("Teams alert sent successfully")
        except Exception as e:
            self.logger.error(f"Failed to send Teams alert: {e}")
    
    def send_email_alert(self, subject: str, message: str, smtp_config: Dict):
        """Send alert via email (requires SMTP configuration)"""
        try:
            import smtplib
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart
            
            msg = MIMEMultipart()
            msg['From'] = smtp_config.get('from')
            msg['To'] = ', '.join(smtp_config.get('to', []))
            msg['Subject'] = subject
            msg.attach(MIMEText(message, 'plain'))
            
            server = smtplib.SMTP(smtp_config.get('host'), smtp_config.get('port', 587))
            if smtp_config.get('tls', True):
                server.starttls()
            if smtp_config.get('username') and smtp_config.get('password'):
                server.login(smtp_config['username'], smtp_config['password'])
            
            server.send_message(msg)
            server.quit()
            self.logger.info("Email alert sent successfully")
        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")
    
    def send_alerts(self):
        """Send alerts for certificates that require attention"""
        alerting_config = self.config.get('alerting', {})
        
        if not alerting_config.get('enabled', False):
            return
        
        critical_results = [r for r in self.results if r.alert_level in [AlertLevel.CRITICAL, AlertLevel.ERROR]]
        
        if not critical_results:
            return
        
        # Build alert message
        message_lines = ["SSL Certificate Expiration Alerts:\n"]
        for result in critical_results:
            message_lines.append(
                f"• {result.domain}: {result.status} "
                f"(Expires: {result.expiration_date.strftime('%Y-%m-%d %H:%M:%S')})"
            )
        message = "\n".join(message_lines)
        
        # Send Slack alert
        if alerting_config.get('slack', {}).get('webhook_url'):
            self.send_slack_alert(message, alerting_config['slack']['webhook_url'])
        
        # Send Teams alert
        if alerting_config.get('teams', {}).get('webhook_url'):
            self.send_teams_alert(message, alerting_config['teams']['webhook_url'])
        
        # Send Email alert
        if alerting_config.get('email', {}).get('enabled'):
            smtp_config = alerting_config['email']
            subject = "SSL Certificate Expiration Alert"
            self.send_email_alert(subject, message, smtp_config)
    
    def get_results_json(self) -> Dict:
        """Get results as dictionary for JSON output"""
        return {
            'success': True,
            'generated': datetime.now().isoformat(),
            'total': len(self.results),
            'results': [
                {
                    'domain': r.domain,
                    'expiration_date': r.expiration_date.isoformat(),
                    'days_until_expiry': r.days_until_expiry,
                    'is_valid': r.is_valid,
                    'status': r.status,
                    'alert_level': r.alert_level.value
                }
                for r in self.results
            ],
            'summary': {
                'valid': sum(1 for r in self.results if r.is_valid),
                'warnings': sum(1 for r in self.results if r.alert_level == AlertLevel.WARNING),
                'errors': sum(1 for r in self.results if r.alert_level == AlertLevel.ERROR),
                'critical': sum(1 for r in self.results if r.alert_level == AlertLevel.CRITICAL)
            }
        }


def main():
    """Main entry point - outputs JSON to stdout"""
    parser = argparse.ArgumentParser(description='Check SSL/TLS certificate expiration dates')
    parser.add_argument(
        '-c', '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    
    args = parser.parse_args()
    
    try:
        checker = CertificateChecker(args.config)
        checker.check_all_certificates()
        checker.send_alerts()
        
        # Output JSON to stdout
        results_json = checker.get_results_json()
        print(json.dumps(results_json, indent=2))
        
        # Exit with 0 on success - certificate validity is just data, not a script failure
        # Only exit with non-zero codes if the script itself fails (config errors, etc.)
        sys.exit(0)
            
    except FileNotFoundError as e:
        error_json = {
            'success': False,
            'error': str(e),
            'error_type': 'FileNotFoundError'
        }
        print(json.dumps(error_json, indent=2))  # Output to stdout, not stderr
        sys.exit(1)
    except Exception as e:
        error_json = {
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__
        }
        print(json.dumps(error_json, indent=2))  # Output to stdout, not stderr
        sys.exit(1)


if __name__ == '__main__':
    main()

