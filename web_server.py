#!/usr/bin/env python3
"""
Flask web server for SSL/TLS Certificate Checker
Calls cert_checker.py and renders results in HTML
"""

import json
import subprocess
import sys
import os
from pathlib import Path
from flask import Flask, render_template, jsonify, request
from datetime import datetime

app = Flask(__name__)
app.config['CONFIG_PATH'] = 'config.yaml'


def run_checker(config_path: str) -> dict:
    """Run cert_checker.py and return JSON results"""
    try:
        # Use sys.executable to ensure we use the same Python interpreter
        script_dir = os.path.dirname(os.path.abspath(__file__))
        cert_checker_path = os.path.join(script_dir, 'cert_checker.py')
        
        # Resolve config path relative to script directory if not absolute
        if not os.path.isabs(config_path):
            config_path = os.path.join(script_dir, config_path)
        
        result = subprocess.run(
            [sys.executable, '-O', cert_checker_path, '-c', config_path],
            capture_output=True,
            text=True,
            timeout=300,  # 5 minute timeout
            cwd=script_dir  # Ensure correct working directory
        )
        
        # Try to parse JSON from stdout first (this is where cert_checker.py outputs JSON)
        # Note: cert_checker.py exits with non-zero codes (1=critical, 2=errors) even on success
        # Logging goes to stderr, but JSON is always in stdout
        if result.stdout:
            try:
                data = json.loads(result.stdout)
                # If we got valid JSON, return it regardless of exit code
                # Exit codes 1 and 2 are normal when certificates have issues
                return data
            except json.JSONDecodeError:
                # stdout exists but isn't valid JSON - this is an error
                pass
        
        # If we get here, stdout was empty or invalid JSON
        # Check stderr for error JSON (only for actual errors)
        if result.stderr:
            try:
                error_data = json.loads(result.stderr)
                return {
                    'success': False,
                    'error': error_data.get('error', 'Unknown error'),
                    'error_type': error_data.get('error_type', 'Unknown')
                }
            except json.JSONDecodeError:
                # stderr contains logging output, not JSON
                # This means the script failed but didn't output error JSON
                return {
                    'success': False,
                    'error': f'Script execution failed. Exit code: {result.returncode}',
                    'error_type': 'ExecutionError',
                    'stderr_preview': result.stderr[:500] if result.stderr else ''
                }
        
        # No output at all
        return {
            'success': False,
            'error': f'No output from script. Exit code: {result.returncode}',
            'error_type': 'ExecutionError'
        }
    except subprocess.TimeoutExpired:
        return {
            'success': False,
            'error': 'Certificate check timed out',
            'error_type': 'TimeoutError'
        }
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'error_type': type(e).__name__
        }


@app.route('/')
def index():
    """Main web interface"""
    config_path = app.config.get('CONFIG_PATH', 'config.yaml')
    data = run_checker(config_path)
    return render_template('index.html', data=data)


@app.route('/check', methods=['POST'])
def trigger_check():
    """Trigger a new certificate check"""
    config_path = app.config.get('CONFIG_PATH', 'config.yaml')
    data = run_checker(config_path)
    return jsonify(data)


@app.route('/api/results')
def api_results():
    """Get results as JSON API"""
    config_path = app.config.get('CONFIG_PATH', 'config.yaml')
    data = run_checker(config_path)
    return jsonify(data)


@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Flask web server for SSL Certificate Checker')
    parser.add_argument(
        '-c', '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--host',
        default='0.0.0.0',
        help='Host to bind to (default: 0.0.0.0)'
    )
    parser.add_argument(
        '--port',
        type=int,
        default=8080,
        help='Port to bind to (default: 8080)'
    )
    
    args = parser.parse_args()
    
    # Set config path
    app.config['CONFIG_PATH'] = args.config
    
    # Run Flask app
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == '__main__':
    main()

