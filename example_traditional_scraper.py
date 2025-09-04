#!/usr/bin/env python3
"""
Traditional Scraper Example

This script demonstrates how to use the AI-generated selectors
for traditional scraping without AI using BeautifulSoup.
"""

import json
import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Any
from urllib.parse import urljoin, urlparse

def load_scraper_config(config_file: str = "scraper_config.json") -> Dict[str, Any]:
    """Load scraper configuration from JSON file"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: {config_file} not found. Run extract_selectors.py first.")
        return {}
    except json.JSONDecodeError:
        print(f"Error: Invalid JSON in {config_file}")
        return {}

def scrape_page_with_selectors(url: str, selectors: Dict[str, str]) -> List[Dict[str, Any]]:
    """Scrape a page using the provided selectors"""
    try:
        # Send GET request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract data using selectors
        results = []
        
        # Find all container elements
        containers = soup.select(selectors.get('container', 'div'))
        
        for container in containers:
            item_data = {}
            
            # Extract data for each selector
            for field, selector in selectors.items():
                if field == 'container':
                    continue
                    
                try:
                    # Try to find element within container first
                    elements = container.select(selector)
                    if not elements:
                        # If not found in container, search globally
                        elements = soup.select(selector)
                    
                    if elements:
                        if field == 'link':
                            # Extract href for links
                            item_data[field] = [elem.get('href', '') for elem in elements if elem.get('href')]
                        elif field == 'image':
                            # Extract src for images
                            item_data[field] = [elem.get('src', '') for elem in elements if elem.get('src')]
                        else:
                            # Extract text content
                            item_data[field] = [elem.get_text(strip=True) for elem in elements if elem.get_text(strip=True)]
                    else:
                        item_data[field] = []
                        
                except Exception as e:
                    print(f"Warning: Error extracting {field} with selector '{selector}': {e}")
                    item_data[field] = []
            
            # Only add items that have some data
            if any(item_data.values()):
                results.append(item_data)
        
        return results
        
    except requests.RequestException as e:
        print(f"Error fetching {url}: {e}")
        return []
    except Exception as e:
        print(f"Error parsing page {url}: {e}")
        return []

def clean_and_format_data(raw_data: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Clean and format the extracted data"""
    cleaned_data = []
    
    for item in raw_data:
        cleaned_item = {}
        
        for field, values in item.items():
            if isinstance(values, list) and values:
                # Take the first non-empty value
                cleaned_item[field] = values[0] if values[0] else ''
            elif isinstance(values, str):
                cleaned_item[field] = values
            else:
                cleaned_item[field] = ''
        
        # Only add items with meaningful content
        if any(cleaned_item.values()):
            cleaned_data.append(cleaned_item)
    
    return cleaned_data

def save_results(data: List[Dict[str, str]], output_file: str = "traditional_scraping_results.json"):
    """Save scraping results to JSON file"""
    results = {
        "scraped_at": str(pd.Timestamp.now()) if 'pd' in globals() else "unknown",
        "total_items": len(data),
        "data": data
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Results saved to {output_file}")

def main():
    """Main function to demonstrate traditional scraping with AI-generated selectors"""
    print("🔧 Traditional Scraper with AI-Generated Selectors")
    print("=" * 50)
    
    # Load configuration
    config = load_scraper_config()
    if not config:
        return
    
    target_url = config.get('target_url', '')
    selectors = config.get('selectors', {})
    
    if not target_url or not selectors:
        print("Error: Invalid configuration. Missing target_url or selectors.")
        return
    
    print(f"🎯 Target URL: {target_url}")
    print(f"🔍 Using {len(selectors)} selectors")
    
    # Display selectors
    print("\n📋 Selectors:")
    for field, selector in selectors.items():
        print(f"  {field}: {selector}")
    
    print("\n🚀 Starting scraping...")
    
    # Scrape the page
    raw_data = scrape_page_with_selectors(target_url, selectors)
    
    if not raw_data:
        print("❌ No data extracted. Check selectors or URL.")
        return
    
    print(f"📊 Extracted {len(raw_data)} raw items")
    
    # Clean and format data
    cleaned_data = clean_and_format_data(raw_data)
    
    print(f"✨ Cleaned to {len(cleaned_data)} items")
    
    # Display sample results
    print("\n📋 Sample Results:")
    for i, item in enumerate(cleaned_data[:3]):
        print(f"\nItem {i+1}:")
        for field, value in item.items():
            if value:
                print(f"  {field}: {value[:100]}{'...' if len(value) > 100 else ''}")
    
    # Save results
    save_results(cleaned_data)
    
    print("\n🎉 Traditional scraping completed!")
    print(f"\n📈 Summary:")
    print(f"  • Items extracted: {len(cleaned_data)}")
    print(f"  • Selectors used: {len(selectors)}")
    print(f"  • Success rate: {len(cleaned_data)/len(raw_data)*100:.1f}%" if raw_data else "  • Success rate: 0%")
    
    print("\n💡 Tips:")
    print("  • Test selectors on multiple similar pages")
    print("  • Add error handling for production use")
    print("  • Consider rate limiting for large-scale scraping")
    print("  • Validate extracted data quality")

if __name__ == "__main__":
    main()