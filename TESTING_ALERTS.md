# Testing Alert Functionality

This guide provides methods to test Slack, Teams, and Email alerts without access to company services.

## Quick Testing Options

### 1. Webhook Testing Services (Slack & Teams)

Use free webhook testing services to capture and inspect webhook payloads:

#### Option A: webhook.site (Recommended)
1. Visit https://webhook.site
2. Copy your unique webhook URL (e.g., `https://webhook.site/unique-id`)
3. Update `config.yaml`:
   ```yaml
   alerting:
     enabled: true
     slack:
       webhook_url: "https://webhook.site/YOUR-UNIQUE-ID"
   ```
4. Run the checker - you'll see the payload on webhook.site

#### Option B: httpbin.org
1. Use: `https://httpbin.org/post`
2. Update `config.yaml` with this URL
3. Check the response - httpbin echoes back what it receives

#### Option C: RequestBin (Alternative)
1. Visit https://requestbin.com
2. Create a new bin
3. Use the provided URL in your config

### 2. Email Testing

#### Option A: Mailtrap (Recommended for Testing)
1. Sign up for free at https://mailtrap.io
2. Get SMTP credentials from your inbox
3. Update `config.yaml`:
   ```yaml
   alerting:
     enabled: true
     email:
       enabled: true
       host: smtp.mailtrap.io
       port: 2525
       tls: true
       username: "your-mailtrap-username"
       password: "your-mailtrap-password"
       from: "test@example.com"
       to:
         - "test@example.com"
   ```

#### Option B: Local SMTP Server (Python)
Run a simple local SMTP server:
```bash
python3 -m smtpd -n -c DebuggingServer localhost:1025
```
Then update config:
```yaml
alerting:
  enabled: true
  email:
    enabled: true
    host: localhost
    port: 1025
    tls: false
    from: "test@example.com"
    to:
      - "test@example.com"
```

#### Option C: Gmail (Real Email)
1. Enable "App Passwords" in your Google Account
2. Use your Gmail credentials:
   ```yaml
   alerting:
     enabled: true
     email:
       enabled: true
       host: smtp.gmail.com
       port: 587
       tls: true
       username: "your-email@gmail.com"
       password: "your-app-password"  # Not your regular password!
       from: "your-email@gmail.com"
       to:
         - "your-email@gmail.com"
   ```

## Triggering Alerts for Testing

To trigger alerts, you need certificates that are in ERROR or CRITICAL state. Options:

### Option 1: Use Existing Invalid Certificate
Your config already has `muc-hor-gw-0.haeutle-it.de` which has certificate issues. This should trigger ERROR alerts.

### Option 2: Lower Thresholds Temporarily
Temporarily lower thresholds to trigger alerts on valid certificates:
```yaml
thresholds:
  warning: 365    # Will trigger on most certificates
  error: 200
  critical: 100
```

### Option 3: Test with Expired Certificate Domain
Add a domain with an expired certificate (if you have access to one).

## Testing Steps

1. **Configure alerts** in `config.yaml` using one of the methods above
2. **Enable alerting**: Set `alerting.enabled: true`
3. **Run the checker**:
   ```bash
   python cert_checker_cli.py -c config.yaml
   ```
4. **Check the results**:
   - For webhooks: Check webhook.site or httpbin response
   - For email: Check Mailtrap inbox or your email

## Example Test Configuration

Here's a complete test config using webhook.site:

```yaml
alerting:
  enabled: true
  
  slack:
    webhook_url: "https://webhook.site/YOUR-UNIQUE-ID"
  
  teams:
    webhook_url: "https://webhook.site/YOUR-UNIQUE-ID"
  
  email:
    enabled: true
    host: smtp.mailtrap.io
    port: 2525
    tls: true
    username: "your-mailtrap-username"
    password: "your-mailtrap-password"
    from: "test@example.com"
    to:
      - "test@example.com"
```

## Verifying Alert Content

Alerts are only sent when certificates have ERROR or CRITICAL status. The alert message includes:
- Domain name
- Status message
- Expiration date

Example alert message:
```
SSL Certificate Expiration Alerts:

• muc-hor-gw-0.haeutle-it.de: Failed to retrieve certificate (Expires: 2024-01-01 00:00:00)
```

