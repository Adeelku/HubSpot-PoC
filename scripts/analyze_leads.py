#!/usr/bin/env python3
"""
HubSpot Lead Analyzer

Analyzes leads and prospects to identify:
- High-value prospects most likely to convert
- Engagement levels and trends
- Stale leads that need re-engagement
- Conversion potential scoring
"""

import os
import json
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
from dotenv import load_dotenv
from hubspot import HubSpot
import pandas as pd
import numpy as np

# Load environment variables
load_dotenv()


class LeadAnalyzer:
    def __init__(self, access_token: str):
        """Initialize HubSpot client and load configuration."""
        self.client = HubSpot(access_token=access_token)
        self.min_lead_score = int(os.getenv('MIN_LEAD_SCORE', '70'))
        self.stale_days = int(os.getenv('STALE_LEAD_DAYS', '30'))
        
    def fetch_contacts_with_engagement(self) -> pd.DataFrame:
        """Fetch contacts with engagement metrics."""
        properties = [
            "firstname", "lastname", "email", "company", "jobtitle",
            "lifecyclestage", "hs_lead_status", "hubspotscore",
            "createdate", "lastmodifieddate", "notes_last_contacted",
            "hs_analytics_num_page_views", "hs_analytics_num_visits",
            "hs_email_open", "hs_email_click", "hs_analytics_num_event_completions",
            "hs_time_in_subscriber", "hs_time_in_lead", "hs_time_in_marketingqualifiedlead"
        ]
        
        contacts = []
        after = None
        
        try:
            while True:
                api_response = self.client.crm.contacts.basic_api.get_page(
                    limit=100,
                    properties=properties,
                    after=after
                )
                
                for contact in api_response.results:
                    contact_dict = {"id": contact.id}
                    contact_dict.update(contact.properties)
                    contacts.append(contact_dict)
                
                if api_response.paging and api_response.paging.next:
                    after = api_response.paging.next.after
                else:
                    break
                    
        except Exception as e:
            print(f"Error fetching contacts: {e}")
        
        return pd.DataFrame(contacts)
    
    def calculate_engagement_score(self, row: pd.Series) -> float:
        """
        Calculate engagement score based on multiple factors.
        
        Returns score from 0-100
        """
        score = 0.0
        
        # Page views (0-25 points)
        page_views = self._safe_int(row.get('hs_analytics_num_page_views', 0))
        score += min(page_views / 20 * 25, 25)
        
        # Site visits (0-20 points)
        visits = self._safe_int(row.get('hs_analytics_num_visits', 0))
        score += min(visits / 10 * 20, 20)
        
        # Email engagement (0-25 points)
        email_opens = self._safe_int(row.get('hs_email_open', 0))
        email_clicks = self._safe_int(row.get('hs_email_click', 0))
        score += min((email_opens + email_clicks * 2) / 15 * 25, 25)
        
        # Event completions (0-30 points)
        events = self._safe_int(row.get('hs_analytics_num_event_completions', 0))
        score += min(events / 5 * 30, 30)
        
        return round(score, 2)
    
    def calculate_recency_score(self, row: pd.Series) -> float:
        """
        Calculate recency score based on last contact date.
        
        Returns score from 0-100 (100 = contacted recently, 0 = very old)
        """
        last_contacted = row.get('notes_last_contacted')
        if not last_contacted:
            last_contacted = row.get('lastmodifieddate')
        
        if not last_contacted:
            return 0
        
        try:
            last_date = datetime.fromisoformat(str(last_contacted).replace('Z', '+00:00'))
            days_ago = (datetime.now(last_date.tzinfo) - last_date).days
            
            # Score: 100 if contacted today, decreasing to 0 at 180 days
            score = max(0, 100 - (days_ago / 180 * 100))
            return round(score, 2)
        except Exception:
            return 0
    
    def calculate_conversion_potential(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate overall conversion potential score.
        
        Combines:
        - HubSpot Score (40%)
        - Engagement Score (30%)
        - Recency Score (20%)
        - Lifecycle Stage (10%)
        """
        # Calculate component scores
        df['engagement_score'] = df.apply(self.calculate_engagement_score, axis=1)
        df['recency_score'] = df.apply(self.calculate_recency_score, axis=1)
        
        # Lifecycle stage score
        lifecycle_scores = {
            'evangelist': 100,
            'customer': 95,
            'opportunity': 90,
            'salesqualifiedlead': 85,
            'marketingqualifiedlead': 75,
            'lead': 60,
            'subscriber': 40,
            'other': 20
        }
        df['lifecycle_score'] = df['lifecyclestage'].map(
            lambda x: lifecycle_scores.get(str(x).lower(), 20)
        )
        
        # HubSpot score (normalize to 0-100)
        df['hubspot_score_normalized'] = df['hubspotscore'].apply(
            lambda x: min(self._safe_int(x), 100)
        )
        
        # Calculate weighted conversion potential
        df['conversion_potential'] = (
            df['hubspot_score_normalized'] * 0.40 +
            df['engagement_score'] * 0.30 +
            df['recency_score'] * 0.20 +
            df['lifecycle_score'] * 0.10
        ).round(2)
        
        return df
    
    def identify_high_value_prospects(self, df: pd.DataFrame, top_n: int = 50) -> pd.DataFrame:
        """Identify top high-value prospects."""
        return df.nlargest(top_n, 'conversion_potential')
    
    def identify_stale_leads(self, df: pd.DataFrame) -> pd.DataFrame:
        """Identify leads that haven't been contacted recently."""
        now = datetime.now()
        cutoff_date = now - timedelta(days=self.stale_days)
        
        def is_stale(row):
            last_contacted = row.get('notes_last_contacted')
            if not last_contacted:
                last_contacted = row.get('lastmodifieddate')
            
            if not last_contacted:
                return True
            
            try:
                last_date = datetime.fromisoformat(str(last_contacted).replace('Z', '+00:00'))
                return last_date < cutoff_date.replace(tzinfo=last_date.tzinfo)
            except Exception:
                return True
        
        stale_mask = df.apply(is_stale, axis=1)
        stale_leads = df[stale_mask & (df['conversion_potential'] > 50)]
        
        return stale_leads.sort_values('conversion_potential', ascending=False)
    
    def generate_engagement_report(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Generate comprehensive engagement report."""
        report = {
            "total_contacts": len(df),
            "high_potential_count": len(df[df['conversion_potential'] >= 70]),
            "medium_potential_count": len(df[(df['conversion_potential'] >= 40) & (df['conversion_potential'] < 70)]),
            "low_potential_count": len(df[df['conversion_potential'] < 40]),
            "average_engagement_score": df['engagement_score'].mean().round(2),
            "average_conversion_potential": df['conversion_potential'].mean().round(2),
            "stale_leads_count": len(self.identify_stale_leads(df)),
            "lifecycle_distribution": df['lifecyclestage'].value_counts().to_dict()
        }
        
        return report
    
    @staticmethod
    def _safe_int(value: Any, default: int = 0) -> int:
        """Safely convert value to integer."""
        try:
            return int(float(value))
        except (ValueError, TypeError):
            return default
    
    def export_analysis(self, df: pd.DataFrame, filename: str):
        """Export analysis results to Excel."""
        with pd.ExcelWriter(filename, engine='openpyxl') as writer:
            # All contacts with scores
            df.to_excel(writer, sheet_name='All Contacts', index=False)
            
            # High-value prospects
            high_value = self.identify_high_value_prospects(df)
            high_value.to_excel(writer, sheet_name='High Value Prospects', index=False)
            
            # Stale leads
            stale = self.identify_stale_leads(df)
            stale.to_excel(writer, sheet_name='Stale Leads', index=False)
            
            # Summary statistics
            report = self.generate_engagement_report(df)
            summary_df = pd.DataFrame([report])
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
        
        print(f"Analysis exported to {filename}")


def main():
    """Main execution function."""
    access_token = os.getenv('HUBSPOT_ACCESS_TOKEN')
    if not access_token:
        print("Error: HUBSPOT_ACCESS_TOKEN not found in environment variables")
        return
    
    print("Initializing Lead Analyzer...")
    analyzer = LeadAnalyzer(access_token)
    
    print("Fetching contacts and engagement data...")
    df = analyzer.fetch_contacts_with_engagement()
    
    if df.empty:
        print("No contacts found")
        return
    
    print(f"Analyzing {len(df)} contacts...")
    df = analyzer.calculate_conversion_potential(df)
    
    # Generate report
    report = analyzer.generate_engagement_report(df)
    print("\n=== Lead Analysis Report ===")
    print(f"Total Contacts: {report['total_contacts']}")
    print(f"High Potential (>70): {report['high_potential_count']}")
    print(f"Medium Potential (40-70): {report['medium_potential_count']}")
    print(f"Low Potential (<40): {report['low_potential_count']}")
    print(f"Stale Leads: {report['stale_leads_count']}")
    print(f"Average Engagement Score: {report['average_engagement_score']}")
    print(f"Average Conversion Potential: {report['average_conversion_potential']}")
    
    # Show top prospects
    print("\n=== Top 10 High-Value Prospects ===")
    top_prospects = analyzer.identify_high_value_prospects(df, 10)
    for idx, row in top_prospects.iterrows():
        name = f"{row.get('firstname', '')} {row.get('lastname', '')}".strip()
        company = row.get('company', 'N/A')
        score = row['conversion_potential']
        email = row.get('email', 'N/A')
        print(f"{name} ({company}) - Score: {score} - {email}")
    
    # Export results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_file = f"data/lead_analysis_{timestamp}.xlsx"
    analyzer.export_analysis(df, output_file)
    print(f"\nFull analysis exported to: {output_file}")


if __name__ == "__main__":
    main()
