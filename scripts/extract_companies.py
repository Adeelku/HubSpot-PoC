#!/usr/bin/env python3
"""
HubSpot Company Data Extractor

Extracts company data from HubSpot CRM including:
- Company profiles
- Associated contacts
- Deal pipeline information
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv
from hubspot import HubSpot
import pandas as pd

load_dotenv()


class HubSpotCompanyExtractor:
    def __init__(self, access_token: str):
        """Initialize HubSpot client."""
        self.client = HubSpot(access_token=access_token)
    
    def get_all_companies(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Fetch all companies from HubSpot."""
        companies = []
        after = None
        
        properties = [
            "name", "domain", "industry", "city", "state", "country",
            "numberofemployees", "annualrevenue", "createdate",
            "hs_lastmodifieddate", "hs_lead_status", "lifecyclestage",
            "notes_last_contacted", "num_associated_contacts",
            "num_associated_deals", "total_revenue"
        ]
        
        try:
            while True:
                api_response = self.client.crm.companies.basic_api.get_page(
                    limit=limit,
                    properties=properties,
                    after=after
                )
                
                for company in api_response.results:
                    company_data = {
                        "id": company.id,
                        "properties": company.properties
                    }
                    companies.append(company_data)
                
                if api_response.paging and api_response.paging.next:
                    after = api_response.paging.next.after
                else:
                    break
                    
        except Exception as e:
            print(f"Error fetching companies: {e}")
        
        return companies
    
    def export_to_csv(self, companies: List[Dict[str, Any]], filename: str):
        """Export companies to CSV."""
        if not companies:
            print("No companies to export")
            return
        
        flattened = []
        for company in companies:
            flat = {"id": company["id"]}
            flat.update(company["properties"])
            flattened.append(flat)
        
        df = pd.DataFrame(flattened)
        df.to_csv(filename, index=False)
        print(f"Exported {len(companies)} companies to {filename}")


def main():
    """Main execution function."""
    access_token = os.getenv('HUBSPOT_ACCESS_TOKEN')
    if not access_token:
        print("Error: HUBSPOT_ACCESS_TOKEN not found")
        return
    
    print("Fetching companies from HubSpot...")
    extractor = HubSpotCompanyExtractor(access_token)
    companies = extractor.get_all_companies()
    
    print(f"Found {len(companies)} companies")
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"data/companies_{timestamp}.csv"
    extractor.export_to_csv(companies, filename)


if __name__ == "__main__":
    main()
