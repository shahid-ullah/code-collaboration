"""
Agent 2: AI Summary Generator using Azure OpenAI
Generates business summaries for document sections using gpt-4
"""
import os
from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

class AISummarizer:
    """Agent for generating AI summaries using Azure OpenAI gpt-5.2-chat"""
    
    def __init__(self):
        self.client = AzureOpenAI(
            api_key=os.getenv("AZURE_OPENAI_API_KEY"),
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
        )
        self.deployment_name = "gpt-5.2-chat"
    
    def generate_management_report_summary(self, management_data: list):
        """
        Generate: Local management structure summary
        From "Management reporting" sheet data
        """
        if not management_data:
            return "No management reporting data available."
        
        # Format the data for the prompt
        formatted_data = "\n".join([
            f"- {person['name']} reports to {person['reports_to']} ({person['country']})"
            for person in management_data
        ])
        
        prompt = f"""Write a concise management structure summary (1 short paragraph) based on the following management reporting information:

{formatted_data}
Keep the tone professional and factual. Write in third person.
"""
        
        response = self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[
                {"role": "system", "content": "You are a transfer pricing documentation specialist creating professional business reports."},
                {"role": "user", "content": prompt}
            ],
        )
        
        return response.choices[0].message.content.strip()
    
    def generate_business_description(self, client_acronym: str, business_strategy: str, year_of_incorporation: str = ""):
        """
        Generate: Description of CLIENT_ACHRONIMOUS's Business
        Based on "Local business strategy" field with year of incorporation
        """
        prompt = f"""Write a comprehensive business description (1 short paragraph) for {client_acronym} based on the following information:

Local Business Strategy:
{business_strategy}

{f"Year of Incorporation: {year_of_incorporation}" if year_of_incorporation else ""}

The description should include: Overview of {client_acronym}'s core business 
- Main products/services and target markets

Keep the tone professional and factual. Write in third person.
"""
        
        response = self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[
                {"role": "system", "content": "You are a transfer pricing documentation specialist creating professional business reports."},
                {"role": "user", "content": prompt}
            ],
        )
        
        return response.choices[0].message.content.strip()
    
    def generate_business_strategy_summary(self, business_strategy: str):
        """
        Generate: Local business strategy summary
        Summary of "Local business strategy" field
        """
        prompt = f"""Create a concise summary (1 short paragraph) of the following local business strategy:

{business_strategy}
Keep the tone professional and factual. Write in third person.
"""
        
        response = self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[
                {"role": "system", "content": "You are a transfer pricing documentation specialist creating professional business reports."},
                {"role": "user", "content": prompt}
            ],
        )
        
        return response.choices[0].message.content.strip()
    
    def generate_restructuring_summary(self, restructuring_info: str):
        """
        Generate: Business restructurings or intangibles transfers summary
        AI-generated summary of "Significant changes in the activities and functions performed 
        by the local entity (such as shifts of production functions to other entities, closures, 
        divestures, intangible transfers, restructurings, etc.)"
        """
        prompt = f"""Summarize the following information in a short summary about business restructurings and significant organizational changes:

{restructuring_info}
Keep the tone professional and factual. Write in third person.
"""
        
        response = self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[
                {"role": "system", "content": "You are a transfer pricing documentation specialist creating professional business reports."},
                {"role": "user", "content": prompt}
            ],
        )
        
        return response.choices[0].message.content.strip()