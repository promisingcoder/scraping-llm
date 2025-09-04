#!/usr/bin/env python3
"""
Example usage script for the StealthScraper
Demonstrates various scraping capabilities with debugging
"""

import time
import json
from scraper import StealthScraper
from utils.logger import setup_logger

def demo_basic_navigation():
    """Demonstrate basic navigation and element mapping"""
    logger = setup_logger('demo_basic')
    logger.info("=== Demo: Basic Navigation and Element Mapping ===")
    
    with StealthScraper(headless=False) as scraper:
        # Navigate to a test page
        if scraper.navigate_to("https://bot.sannysoft.com/"):
            logger.info("Successfully navigated to bot detection test page")
            
            # Wait a moment for page to fully load
            time.sleep(3)
            
            # Get all page elements
            elements = scraper.get_page_elements()
            logger.info(f"Found {len(elements)} mapped text-element pairs")
            
            # Display some of the mapped elements
            logger.info("Sample mapped elements:")
            for i, (text, element) in enumerate(list(elements.items())[:10]):
                try:
                    tag_name = element.tag_name
                    logger.info(f"  {i+1}. Text: '{text}' -> Element: <{tag_name}>")
                except Exception as e:
                    logger.debug(f"Error getting element info: {e}")
            
            # Take a screenshot
            screenshot_path = scraper.take_screenshot("bot_detection_test.png")
            logger.info(f"Screenshot saved: {screenshot_path}")
            
        else:
            logger.error("Failed to navigate to test page")

def demo_element_interaction():
    """Demonstrate element interaction capabilities"""
    logger = setup_logger('demo_interaction')
    logger.info("=== Demo: Element Interaction ===")
    
    with StealthScraper(headless=False) as scraper:
        # Navigate to a form page for testing
        if scraper.navigate_to("https://httpbin.org/forms/post"):
            logger.info("Navigated to form test page")
            
            time.sleep(2)
            
            # Get all elements to see what's available
            elements = scraper.get_page_elements()
            logger.info(f"Found {len(elements)} elements on the form page")
            
            # Try to find and interact with form elements
            # Look for input fields by their labels or placeholders
            for text, element in elements.items():
                try:
                    tag_name = element.tag_name.lower()
                    if tag_name in ['input', 'textarea', 'select']:
                        input_type = element.get_attribute('type') or 'text'
                        name = element.get_attribute('name') or 'unnamed'
                        logger.info(f"Found input: '{text}' -> <{tag_name}> type='{input_type}' name='{name}'")
                except Exception as e:
                    logger.debug(f"Error analyzing element: {e}")
            
            # Try to fill out the form
            if scraper.type_in_element_by_text("custname", "John Doe", partial_match=True):
                logger.info("Successfully filled customer name")
            
            if scraper.type_in_element_by_text("custtel", "123-456-7890", partial_match=True):
                logger.info("Successfully filled customer telephone")
            
            if scraper.type_in_element_by_text("custemail", "john@example.com", partial_match=True):
                logger.info("Successfully filled customer email")
            
            # Take screenshot of filled form
            scraper.take_screenshot("filled_form.png")
            
        else:
            logger.error("Failed to navigate to form page")

def demo_text_search():
    """Demonstrate text-based element searching"""
    logger = setup_logger('demo_search')
    logger.info("=== Demo: Text-based Element Search ===")
    
    with StealthScraper(headless=False) as scraper:
        # Navigate to a content-rich page
        if scraper.navigate_to("https://example.com"):
            logger.info("Navigated to example.com")
            
            time.sleep(2)
            
            # Search for elements containing specific patterns
            search_patterns = ["example", "more", "information", "domain"]
            
            for pattern in search_patterns:
                matches = scraper.search_elements_by_pattern(pattern, use_regex=False)
                logger.info(f"Pattern '{pattern}' found in {len(matches)} elements:")
                
                for text, element in matches[:3]:  # Show first 3 matches
                    try:
                        tag_name = element.tag_name
                        logger.info(f"  - '{text}' in <{tag_name}>")
                    except Exception as e:
                        logger.debug(f"Error getting element info: {e}")
            
            # Try regex search
            regex_matches = scraper.search_elements_by_pattern(r"\b\w+@\w+\.\w+\b", use_regex=True)
            logger.info(f"Email pattern found in {len(regex_matches)} elements")
            
            # Get specific element text
            title_text = scraper.get_element_text("Example Domain", partial_match=True)
            if title_text:
                logger.info(f"Found title text: '{title_text}'")
            
        else:
            logger.error("Failed to navigate to example.com")

def demo_stealth_capabilities():
    """Demonstrate stealth browsing capabilities"""
    logger = setup_logger('demo_stealth')
    logger.info("=== Demo: Stealth Capabilities ===")
    
    with StealthScraper(headless=False) as scraper:
        # Test stealth on bot detection sites
        test_sites = [
            "https://bot.sannysoft.com/",
            "https://intoli.com/blog/not-possible-to-block-chrome-headless/chrome-headless-test.html"
        ]
        
        for site in test_sites:
            logger.info(f"Testing stealth capabilities on: {site}")
            
            if scraper.navigate_to(site):
                time.sleep(5)  # Wait for detection tests to complete
                
                # Get page elements to see detection results
                elements = scraper.get_page_elements()
                
                # Look for detection indicators
                detection_keywords = ["detected", "bot", "automation", "webdriver", "headless"]
                
                for keyword in detection_keywords:
                    matches = scraper.search_elements_by_pattern(keyword, use_regex=False)
                    if matches:
                        logger.warning(f"Potential detection indicator '{keyword}' found:")
                        for text, _ in matches[:2]:
                            logger.warning(f"  - '{text}'")
                
                # Take screenshot for manual review
                filename = site.replace("https://", "").replace("/", "_") + ".png"
                scraper.take_screenshot(filename)
                logger.info(f"Screenshot saved for manual review: {filename}")
                
            else:
                logger.error(f"Failed to navigate to {site}")

def demo_advanced_features():
    """Demonstrate advanced scraping features"""
    logger = setup_logger('demo_advanced')
    logger.info("=== Demo: Advanced Features ===")
    
    with StealthScraper(headless=False, window_size=(1366, 768)) as scraper:
        if scraper.navigate_to("https://httpbin.org/"):
            logger.info("Navigated to httpbin.org for advanced testing")
            
            time.sleep(2)
            
            # Execute custom JavaScript
            page_title = scraper.execute_script("return document.title;")
            logger.info(f"Page title via JavaScript: '{page_title}'")
            
            # Get page dimensions
            dimensions = scraper.execute_script(
                "return {width: window.innerWidth, height: window.innerHeight};"
            )
            logger.info(f"Page dimensions: {dimensions}")
            
            # Get all links on the page
            links = scraper.execute_script(
                "return Array.from(document.querySelectorAll('a')).map(a => ({text: a.textContent.trim(), href: a.href}));"
            )
            logger.info(f"Found {len(links)} links on the page:")
            for link in links[:5]:  # Show first 5 links
                logger.info(f"  - '{link['text']}' -> {link['href']}")
            
            # Get page source and analyze
            page_source = scraper.get_page_source()
            logger.info(f"Page source length: {len(page_source)} characters")
            
            # Count different element types
            element_counts = scraper.execute_script("""
                const tags = {};
                document.querySelectorAll('*').forEach(el => {
                    const tag = el.tagName.toLowerCase();
                    tags[tag] = (tags[tag] || 0) + 1;
                });
                return tags;
            """)
            
            logger.info("Element type distribution:")
            for tag, count in sorted(element_counts.items()):
                logger.info(f"  {tag}: {count}")

def main():
    """Run all demonstration functions"""
    logger = setup_logger('main_demo')
    logger.info("Starting StealthScraper demonstration")
    
    demos = [
        ("Basic Navigation", demo_basic_navigation),
        ("Element Interaction", demo_element_interaction),
        ("Text Search", demo_text_search),
        ("Stealth Capabilities", demo_stealth_capabilities),
        ("Advanced Features", demo_advanced_features)
    ]
    
    for demo_name, demo_func in demos:
        try:
            logger.info(f"\n{'='*60}")
            logger.info(f"Running demo: {demo_name}")
            logger.info(f"{'='*60}")
            
            demo_func()
            
            logger.info(f"Demo '{demo_name}' completed successfully")
            
        except Exception as e:
            logger.error(f"Demo '{demo_name}' failed with error: {str(e)}")
        
        # Wait between demos
        time.sleep(2)
    
    logger.info("\nAll demonstrations completed!")
    logger.info("Check the generated screenshots and log files for detailed results.")

if __name__ == "__main__":
    main()