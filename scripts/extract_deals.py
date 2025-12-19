#!/usr/bin/env python3
"""
HubSpot Deals Extractor

Extracts deal pipeline data from HubSpot CRM including:
- Deal stages and values
- Associated contacts and companies
- Close dates and probabilities
"""

import os
import json
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv
from hubspot import HubSpot
import pandas as pd

load_dotenv()


class HubSpotDealsExtractor:
    def __init__(self, access_token: str):
        """Initialize HubSpot client."""
        self.client = HubSpot(access_token=access_token)
    
    def get_all_deals(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Fetch all deals from HubSpot."""
        deals = []
        after = None
        
        properties = [
            "dealname", "dealstage", "pipeline", "amount",
            "closedate", "createdate", "hs_lastmodifieddate",
            "hs_deal_stage_probability", "dealtype",
            "num_associated_contacts", "hs_forecast_amount",
            "hs_deal_stage_probability_shadow"
        ]
        
        try:
            while True:
                api_response = self.client.crm.deals.basic_api.get_page(
                    limit=limit,
                    properties=properties,
                    after=after
                )
                
                for deal in api_response.results:
                    deal_data = {
                        "id": deal.id,
                        "properties": deal.properties
                    }
                    deals.append(deal_data)
                
                if api_response.paging and api_response.paging.next:
                    after = api_response.paging.next.after
                else:
                    break
                    
        except Exception as e:
            print(f"Error fetching deals: {e}")
        
        return deals
    
    def export_to_csv(self, deals: List[Dict[str, Any]], filename: str):
        """Export deals to CSV."""
        if not deals:
            print("No deals to export")
            return
        
        flattened = []
        for deal in deals:
            flat = {"id": deal["id"]}
            flat.update(deal["properties"])
            flattened.append(flat)
        
        df = pd.DataFrame(flattened)
        df.to_csv(filename, index=False)
        print(f"Exported {len(deals)} deals to {filename}")
    
    def get_pipeline_summary(self, deals: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate pipeline summary statistics."""
        if not deals:
            return {}
        
        total_value = 0
        stage_counts = {}
        stage_values = {}
        
        for deal in deals:
            props = deal['properties']
            
            # Track stage distribution
            stage = props.get('dealstage', 'unknown')
            stage_counts[stage] = stage_counts.get(stage, 0) + 1
            
            # Track value by stage
            amount = props.get('amount')
            if amount:
                try:
                    value = float(amount)
                    total_value += value
                    stage_values[stage] = stage_values.get(stage, 0) + value
                except (ValueError, TypeError):
                    pass
        
        return {
            "total_deals": len(deals),
            "total_pipeline_value": total_value,
            "deals_by_stage": stage_counts,
            "value_by_stage": stage_values
        }


def main():
    """Main execution function."""
    access_token = os.getenv('HUBSPOT_ACCESS_TOKEN')
    if not access_token:
        print("Error: HUBSPOT_ACCESS_TOKEN not found")
        return
    
    print("Fetching deals from HubSpot...")
    extractor = HubSpotDealsExtractor(access_token)
    deals = extractor.get_all_deals()
    
    print(f"Found {len(deals)} deals")
    
    # Print summary
    summary = extractor.get_pipeline_summary(deals)
    print(f"\nPipeline Summary:")
    print(f"Total Deals: {summary['total_deals']}")
    print(f"Total Pipeline Value: ${summary['total_pipeline_value']:,.2f}")
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"data/deals_{timestamp}.csv"
    extractor.export_to_csv(deals, filename)


if __name__ == "__main__":
    main()
