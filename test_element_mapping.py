#!/usr/bin/env python3
"""
Test script for the StealthScraper that demonstrates element mapping functionality.
This script visits a specific URL and outputs all visible element text-to-element mappings.
"""

import sys
import os
import logging
from pprint import pprint

# Add the current directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scraper import StealthScraper
from utils.logger import setup_logger

def test_element_mapping():
    """
    Test the element mapping functionality on the specified URL.
    """
    # Setup logging
    logger = setup_logger('test_element_mapping', level=logging.INFO)
    
    # Target URL
    url = "https://brazoslandcompany.com/property/6-675-acres-state-highway-6-s-navasota-tx/"
    
    logger.info(f"Starting element mapping test for URL: {url}")
    
    try:
        # Initialize the scraper
        with StealthScraper(headless=True) as scraper:
            logger.info("Scraper initialized successfully")
            
            # Navigate to the URL
            logger.info(f"Navigating to: {url}")
            scraper.navigate_to(url)
            
            # Wait for page to load completely
            scraper.interactor.wait_for_page_load(timeout=10)
            logger.info("Page loaded successfully")
            
            # Get all visible element mappings
            logger.info("Extracting visible element mappings...")
            mappings = scraper.mapper.map_page_elements()
            
            # Print results
            print("\n" + "="*80)
            print("VISIBLE ELEMENT TEXT-TO-ELEMENT MAPPINGS")
            print("="*80)
            print(f"URL: {url}")
            print(f"Total visible elements found: {len(mappings)}")
            print("="*80)
            
            # Sort mappings by text length for better readability
            sorted_mappings = sorted(mappings.items(), key=lambda x: len(x[0]))
            
            for i, (text, element) in enumerate(sorted_mappings, 1):
                try:
                    tag = element.tag_name
                    element_id = element.get_attribute('id') or 'N/A'
                    classes = element.get_attribute('class') or 'N/A'
                    
                    print(f"\n[{i:3d}] Text: '{text[:80]}{'...' if len(text) > 80 else ''}'")
                    print(f"      Tag: {tag}")
                    print(f"      ID: {element_id}")
                    print(f"      Classes: {classes}")
                    print("-" * 60)
                except Exception as e:
                    print(f"\n[{i:3d}] Error processing element: {e}")
                    print("-" * 60)
            
            # Additional statistics
            print("\n" + "="*80)
            print("STATISTICS")
            print("="*80)
            
            # Count by tag types
            tag_counts = {}
            for text, element in mappings.items():
                tag = element.tag_name
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
            
            print("\nElement count by tag type:")
            for tag, count in sorted(tag_counts.items()):
                print(f"  {tag}: {count}")
            
            # Show text length distribution
            text_lengths = [len(text) for text in mappings.keys()]
            if text_lengths:
                print(f"\nText length statistics:")
                print(f"  Shortest text: {min(text_lengths)} characters")
                print(f"  Longest text: {max(text_lengths)} characters")
                print(f"  Average text length: {sum(text_lengths) / len(text_lengths):.1f} characters")
            
            # Test specific element searches
            print("\n" + "="*80)
            print("TESTING ELEMENT SEARCH FUNCTIONALITY")
            print("="*80)
            
            # Search for common real estate terms
            search_terms = ['acres', 'price', 'contact', 'property', 'land', 'sale']
            
            for term in search_terms:
                print(f"\nSearching for elements containing '{term}':")
                matching_elements = scraper.mapper.search_elements_by_pattern(term)
                
                if matching_elements:
                    for text, element in matching_elements[:3]:  # Show first 3 matches
                        tag_name = element.tag_name
                        print(f"  - {tag_name}: '{text[:100]}{'...' if len(text) > 100 else ''}'")
                else:
                    print(f"  No elements found containing '{term}'")
            
            logger.info("Element mapping test completed successfully")
            
    except Exception as e:
        logger.error(f"Error during element mapping test: {str(e)}")
        print(f"\nERROR: {str(e)}")
        return False
    
    return True

def main():
    """
    Main function to run the test.
    """
    print("StealthScraper Element Mapping Test")
    print("====================================")
    
    success = test_element_mapping()
    
    if success:
        print("\n✅ Test completed successfully!")
    else:
        print("\n❌ Test failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()