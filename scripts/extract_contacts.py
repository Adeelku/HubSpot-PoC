#!/usr/bin/env python3
"""
HubSpot Contact Extractor

This script extracts contact data from HubSpot CRM including:
- Basic contact information
- Engagement metrics
- Lead scores
- Custom properties
"""

import os
import json
import csv
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv
from hubspot import HubSpot
from hubspot.crm.contacts import ApiException
import pandas as pd

# Load environment variables
load_dotenv()

class HubSpotContactExtractor:
    def __init__(self, access_token: str):
        """Initialize HubSpot client with access token."""
        self.client = HubSpot(access_token=access_token)
        
    def get_all_contacts(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Fetch all contacts from HubSpot.
        
        Args:
            limit: Number of contacts to fetch per API call
            
        Returns:
            List of contact dictionaries
        """
        contacts = []
        after = None
        
        # Properties to retrieve
        properties = [
            "firstname", "lastname", "email", "phone",
            "company", "jobtitle", "lifecyclestage",
            "hs_lead_status", "hubspotscore", "createdate",
            "lastmodifieddate", "hs_analytics_num_page_views",
            "hs_analytics_num_visits", "hs_analytics_num_event_completions",
            "hs_email_open", "hs_email_click", "notes_last_contacted"
        ]
        
        try:
            while True:
                # Fetch batch of contacts
                api_response = self.client.crm.contacts.basic_api.get_page(
                    limit=limit,
                    properties=properties,
                    after=after
                )
                
                # Extract contact data
                for contact in api_response.results:
                    contact_data = {
                        "id": contact.id,
                        "properties": contact.properties
                    }
                    contacts.append(contact_data)
                
                # Check if there are more pages
                if api_response.paging and api_response.paging.next:
                    after = api_response.paging.next.after
                else:
                    break
                    
        except ApiException as e:
            print(f"Exception when calling contacts API: {e}")
            
        return contacts
    
    def get_recent_contacts(self, days: int = 30) -> List[Dict[str, Any]]:
        """
        Get contacts created in the last N days.
        
        Args:
            days: Number of days to look back
            
        Returns:
            List of recent contact dictionaries
        """
        all_contacts = self.get_all_contacts()
        
        # Filter by creation date
        recent_contacts = []
        cutoff_date = datetime.now().timestamp() - (days * 24 * 60 * 60)
        
        for contact in all_contacts:
            create_date_str = contact['properties'].get('createdate')
            if create_date_str:
                create_date = datetime.fromisoformat(create_date_str.replace('Z', '+00:00'))
                if create_date.timestamp() > cutoff_date:
                    recent_contacts.append(contact)
        
        return recent_contacts
    
    def export_to_csv(self, contacts: List[Dict[str, Any]], filename: str):
        """
        Export contacts to CSV file.
        
        Args:
            contacts: List of contact dictionaries
            filename: Output CSV filename
        """
        if not contacts:
            print("No contacts to export")
            return
        
        # Flatten contact data
        flattened_contacts = []
        for contact in contacts:
            flat_contact = {"id": contact["id"]}
            flat_contact.update(contact["properties"])
            flattened_contacts.append(flat_contact)
        
        # Convert to DataFrame and save
        df = pd.DataFrame(flattened_contacts)
        df.to_csv(filename, index=False)
        print(f"Exported {len(contacts)} contacts to {filename}")
    
    def export_to_json(self, contacts: List[Dict[str, Any]], filename: str):
        """
        Export contacts to JSON file.
        
        Args:
            contacts: List of contact dictionaries
            filename: Output JSON filename
        """
        with open(filename, 'w') as f:
            json.dump(contacts, f, indent=2)
        print(f"Exported {len(contacts)} contacts to {filename}")
    
    def get_contact_summary(self, contacts: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Generate summary statistics for contacts.
        
        Args:
            contacts: List of contact dictionaries
            
        Returns:
            Dictionary with summary statistics
        """
        if not contacts:
            return {"total": 0}
        
        # Initialize counters
        lifecycle_stages = {}
        lead_statuses = {}
        total_score = 0
        scored_contacts = 0
        
        for contact in contacts:
            props = contact['properties']
            
            # Count lifecycle stages
            stage = props.get('lifecyclestage', 'unknown')
            lifecycle_stages[stage] = lifecycle_stages.get(stage, 0) + 1
            
            # Count lead statuses
            status = props.get('hs_lead_status', 'unknown')
            lead_statuses[status] = lead_statuses.get(status, 0) + 1
            
            # Calculate average score
            score = props.get('hubspotscore')
            if score:
                try:
                    total_score += int(score)
                    scored_contacts += 1
                except (ValueError, TypeError):
                    pass
        
        summary = {
            "total": len(contacts),
            "lifecycle_stages": lifecycle_stages,
            "lead_statuses": lead_statuses,
            "average_score": round(total_score / scored_contacts, 2) if scored_contacts > 0 else 0
        }
        
        return summary


def main():
    """Main execution function."""
    # Get access token from environment
    access_token = os.getenv('HUBSPOT_ACCESS_TOKEN')
    if not access_token:
        print("Error: HUBSPOT_ACCESS_TOKEN not found in environment variables")
        print("Please create a .env file with your access token")
        return
    
    # Initialize extractor
    print("Connecting to HubSpot...")
    extractor = HubSpotContactExtractor(access_token)
    
    # Fetch all contacts
    print("Fetching contacts...")
    contacts = extractor.get_all_contacts()
    
    # Generate summary
    summary = extractor.get_contact_summary(contacts)
    print("\nContact Summary:")
    print(f"Total Contacts: {summary['total']}")
    print(f"Average Lead Score: {summary['average_score']}")
    print(f"\nLifecycle Stages:")
    for stage, count in summary['lifecycle_stages'].items():
        print(f"  {stage}: {count}")
    
    # Export data
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    csv_file = f"data/contacts_{timestamp}.csv"
    json_file = f"data/contacts_{timestamp}.json"
    
    extractor.export_to_csv(contacts, csv_file)
    extractor.export_to_json(contacts, json_file)
    
    print(f"\nData exported successfully!")
    print(f"CSV: {csv_file}")
    print(f"JSON: {json_file}")


if __name__ == "__main__":
    main()
