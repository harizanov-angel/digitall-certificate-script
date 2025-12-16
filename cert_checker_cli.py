#!/usr/bin/env python3
"""
CLI interface for SSL/TLS Certificate Checker
Processes JSON output from cert_checker.py and displays it in human-readable format
"""

import sys
import json
import argparse
import os
from datetime import datetime
import subprocess


def format_cli_output(data: dict):
    """Format JSON data into CLI-friendly output"""
    if not data.get('success', True):
        print(f"Error: {data.get('error', 'Unknown error')}", file=sys.stderr)
        return
    
    print("\n" + "="*80)
    print("SSL/TLS Certificate Expiration Report")
    print("="*80)
    
    generated = data.get('generated', '')
    if generated:
        try:
            dt = datetime.fromisoformat(generated.replace('Z', '+00:00'))
            print(f"Generated: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
        except:
            print(f"Generated: {generated}")
    
    print(f"Total websites checked: {data.get('total', 0)}")
    print("-"*80)
    
    for result in data.get('results', []):
        status_icon = "✓" if result.get('is_valid', False) else "✗"
        print(f"\n{status_icon} Domain: {result.get('domain', 'N/A')}")
        
        expiration = result.get('expiration_date', '')
        if expiration:
            try:
                dt = datetime.fromisoformat(expiration.replace('Z', '+00:00'))
                print(f"  Expiration Date: {dt.strftime('%Y-%m-%d %H:%M:%S %Z')}")
            except:
                print(f"  Expiration Date: {expiration}")
        else:
            print(f"  Expiration Date: N/A")
        
        print(f"  Days Until Expiry: {result.get('days_until_expiry', 'N/A')}")
        print(f"  Status: {result.get('status', 'N/A')}")
        print(f"  Alert Level: {result.get('alert_level', 'N/A')}")
    
    print("\n" + "="*80)
    
    summary = data.get('summary', {})
    print(f"\nSummary:")
    print(f"  Valid: {summary.get('valid', 0)}")
    print(f"  Warnings: {summary.get('warnings', 0)}")
    print(f"  Errors: {summary.get('errors', 0)}")
    print(f"  Critical: {summary.get('critical', 0)}")
    print("="*80 + "\n")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='CLI interface for SSL/TLS certificate checker')
    parser.add_argument(
        '-c', '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--json-input',
        action='store_true',
        help='Read JSON from stdin instead of calling cert_checker.py'
    )
    
    args = parser.parse_args()
    
    try:
        if args.json_input:
            # Read JSON from stdin
            json_data = json.load(sys.stdin)
            format_cli_output(json_data)
            
            # Exit with 0 on success - certificate validity is just data, not a script failure
            sys.exit(0)
        else:
            # Call cert_checker.py and process output
            # Use sys.executable to ensure we use the same Python interpreter
            script_dir = os.path.dirname(os.path.abspath(__file__))
            cert_checker_path = os.path.join(script_dir, 'cert_checker.py')
            
            result = subprocess.run(
                [sys.executable, '-O', cert_checker_path, '-c', args.config],
                capture_output=True,
                text=True,
                cwd=script_dir  # Ensure correct working directory
            )
            
            if result.returncode != 0 and result.stderr:
                # Try to parse error JSON
                try:
                    error_data = json.loads(result.stderr)
                    print(f"Error: {error_data.get('error', 'Unknown error')}", file=sys.stderr)
                except:
                    print(result.stderr, file=sys.stderr)
                sys.exit(result.returncode)
            
            # Parse JSON output
            try:
                json_data = json.loads(result.stdout)
                format_cli_output(json_data)
                sys.exit(result.returncode)
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON output: {e}", file=sys.stderr)
                print("Raw output:", result.stdout, file=sys.stderr)
                sys.exit(1)
                
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()