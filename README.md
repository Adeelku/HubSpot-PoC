# HubSpot CRM Data Extraction and Analysis

This project helps you extract information from HubSpot CRM to analyze prospects and leads for potential client conversion.

## Features

- ✅ Extract contacts, companies, and deals from HubSpot
- ✅ Analyze lead scoring and engagement metrics
- ✅ Generate reports on prospect conversion potential
- ✅ Support for both HubSpot API and MCP Server approaches

## Prerequisites

1. **HubSpot Account**: You need access to a HubSpot account
2. **API Access**: Create a private app in HubSpot to get API credentials
3. **Python 3.8+**: For running analysis scripts

## Setup Options

### Option 1: Using HubSpot Official MCP Server (Recommended)

The official HubSpot MCP server provides AI-powered interactions with your CRM data.

#### Installation

```bash
# The server will be auto-configured in Claude Desktop
```

#### Configuration

Add this to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json` on Mac or `%APPDATA%\Claude\claude_desktop_config.json` on Windows):

```json
{
  "mcpServers": {
    "hubspot": {
      "command": "npx",
      "args": ["-y", "@hubspot/mcp-server-hubspot"],
      "env": {
        "HUBSPOT_ACCESS_TOKEN": "your-access-token-here"
      }
    }
  }
}
```

#### Get Your HubSpot Access Token

1. Go to HubSpot Settings → Integrations → Private Apps
2. Click "Create private app"
3. Give it a name like "MCP Server"
4. Add these scopes:
   - `crm.objects.contacts.read`
   - `crm.objects.companies.read`
   - `crm.objects.deals.read`
   - `crm.schemas.contacts.read`
   - `crm.schemas.companies.read`
   - `crm.schemas.deals.read`
5. Create the app and copy the access token

### Option 2: Direct API Integration

Use Python scripts to directly interact with HubSpot API.

#### Installation

```bash
cd /home/adeelku/_temp/HubSpot
pip install -r requirements.txt
```

#### Configuration

1. Copy the example environment file:
```bash
cp .env.example .env
```

2. Edit `.env` and add your HubSpot credentials:
```
HUBSPOT_ACCESS_TOKEN=your-access-token-here
```

## Usage

### With MCP Server

Once configured in Claude Desktop, you can ask Claude:

- "Show me all contacts from the last 30 days"
- "List all deals in the pipeline"
- "Analyze which leads have the highest engagement"
- "Find prospects that haven't been contacted recently"
- "Show me companies with open deals"

### With Python Scripts

```bash
# Extract all contacts
python scripts/extract_contacts.py

# Analyze lead scoring
python scripts/analyze_leads.py

# Generate conversion report
python scripts/conversion_report.py
```

## Project Structure

```
HubSpot/
├── README.md                  # This file
├── requirements.txt           # Python dependencies
├── .env.example              # Example environment variables
├── .gitignore                # Git ignore file
├── scripts/
│   ├── extract_contacts.py   # Extract contact data
│   ├── extract_companies.py  # Extract company data
│   ├── extract_deals.py      # Extract deal data
│   ├── analyze_leads.py      # Analyze lead potential
│   └── conversion_report.py  # Generate conversion reports
└── data/
    └── .gitkeep              # Keep data directory

```

## Analysis Features

### Lead Scoring Criteria

The analysis scripts evaluate prospects based on:

1. **Engagement Level**
   - Email opens and clicks
   - Website visits
   - Form submissions
   - Meeting attendance

2. **Demographics**
   - Company size
   - Industry
   - Job title
   - Location

3. **Behavior**
   - Time since last contact
   - Content downloads
   - Demo requests
   - Pricing page visits

4. **Deal Stage**
   - Current pipeline position
   - Deal value
   - Close probability

### Reports Generated

- **High-Value Prospects**: Leads most likely to convert
- **Engagement Report**: Contact engagement metrics
- **Stale Leads**: Prospects that need re-engagement
- **Conversion Funnel**: Analysis of conversion rates by stage

## Security Best Practices

- ✅ Never commit `.env` file with actual tokens
- ✅ Use environment variables for sensitive data
- ✅ Rotate access tokens regularly
- ✅ Grant minimum required scopes
- ✅ Review API usage logs in HubSpot

## Troubleshooting

### MCP Server Issues

1. **Server not connecting**:
   - Verify access token is correct
   - Check Claude Desktop logs: `~/Library/Logs/Claude/mcp*.log`
   - Ensure `npx` is installed: `npm install -g npx`

2. **Permission errors**:
   - Verify your private app has required scopes
   - Check token hasn't expired

### API Script Issues

1. **Authentication errors**:
   - Verify `.env` file exists and has correct token
   - Test token: `curl -H "Authorization: Bearer YOUR_TOKEN" https://api.hubapi.com/crm/v3/objects/contacts`

2. **Rate limiting**:
   - HubSpot has API rate limits (100 requests per 10 seconds)
   - Scripts include automatic retry logic

## Resources

- [HubSpot Developer Documentation](https://developer.hubspot.com/mcp)
- [HubSpot API Reference](https://developers.hubspot.com/docs/api/overview)
- [Model Context Protocol Documentation](https://modelcontextprotocol.io/)
- [HubSpot MCP Server GitHub](https://github.com/HubSpot/mcp-server-hubspot)

## License

MIT License - feel free to use and modify as needed.

## Contributing

Contributions welcome! Please open an issue or submit a pull request.
