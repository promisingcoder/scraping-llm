#!/usr/bin/env python3
"""
Simple test script to output visible element text-to-element mappings
for the Brazos Land Company property page.
"""

import sys
import os

# Add the current directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper import StealthScraper

def main():
    url = "https://brazoslandcompany.com/property/6-675-acres-state-highway-6-s-navasota-tx/"
    
    print(f"Testing element mapping for: {url}")
    print("=" * 80)
    
    try:
        with StealthScraper(headless=False) as scraper:
            print("Navigating to the page...")
            scraper.navigate_to(url)
            
            print("Waiting for page to load...")
            scraper.interactor.wait_for_page_load(timeout=15)
            
            print("Extracting visible element mappings...")
            mappings = scraper.mapper.map_page_elements()
            
            print(f"\nFound {len(mappings)} visible text elements:")
            print("=" * 80)
            
            for i, (text, element) in enumerate(mappings.items(), 1):
                try:
                    # Clean up text for display
                    clean_text = text.strip().replace('\n', ' ').replace('\t', ' ')
                    clean_text = ' '.join(clean_text.split())  # Remove extra whitespace
                    
                    if len(clean_text) > 100:
                        clean_text = clean_text[:97] + "..."
                    
                    tag_name = element.tag_name.upper()
                    element_id = element.get_attribute('id') or 'N/A'
                    classes = element.get_attribute('class') or 'N/A'
                    
                    print(f"[{i:3d}] {tag_name:8} | {clean_text}")
                    print(f"      ID: {element_id}")
                    print(f"      Classes: {classes}")
                    print()
                    
                except Exception as e:
                     print(f"[{i:3d}] Error processing element: {e}")
                     print()
            
            print(f"\nTotal visible elements mapped: {len(mappings)}")
            
    except Exception as e:
        print(f"Error: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = main()
    if success:
        print("\n✅ Mapping test completed successfully!")
    else:
        print("\n❌ Mapping test failed!")
        sys.exit(1)