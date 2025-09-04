import os
import time
from typing import Dict, List, Tuple, Any, Optional
from urllib.parse import urljoin, urlparse

from scraper import StealthScraper
from utils.ai_analyzer import AIAnalyzer
from utils.pattern_detector import PatternDetector
from utils.selector_generator import SelectorGenerator
from utils.logger import log_function_call, setup_logger


class AIScraper:
    """AI-powered web scraper that uses GPT-4o for intelligent pattern detection and selector generation"""
    
    def __init__(self, openai_api_key: Optional[str] = None, headless: bool = True):
        """
        Initialize the AI scraper
        
        Args:
            openai_api_key: OpenAI API key for GPT-4o
            headless: Whether to run browser in headless mode
        """
        self.logger = setup_logger('ai_scraper')
        
        # Initialize components
        self.scraper = StealthScraper(headless=headless)
        self.ai_analyzer = AIAnalyzer(api_key=openai_api_key)
        self.pattern_detector = PatternDetector()
        self.selector_generator = SelectorGenerator()
        
        self.logger.info("AI Scraper initialized with all components")
    
    @log_function_call
    def scrape_with_ai(self, target_url: str, user_request: str, 
                      max_similar_pages: int = 10) -> Dict[str, Any]:
        """
        Main method to scrape a website using AI-powered pattern detection
        
        Args:
            target_url: URL to analyze and scrape
            user_request: Description of what data to extract
            max_similar_pages: Maximum number of similar pages to scrape
            
        Returns:
            Dictionary containing scraped data and analysis results
        """
        self.logger.info(f"Starting AI-powered scraping for: {target_url}")
        self.logger.info(f"User request: {user_request}")
        
        try:
            # Step 1: Initialize browser and navigate to target page
            self.scraper.start_browser()
            self.scraper.navigate_to(target_url)
            self.scraper.interactor.wait_for_page_load()
            
            # Step 2: Get text-to-element mappings
            self.logger.info("Extracting text-to-element mappings...")
            text_mappings = self.scraper.mapper.map_page_elements()
            self.logger.info(f"Found {len(text_mappings)} text-element mappings")
            
            # Step 3: AI analysis to identify patterns
            self.logger.info("Analyzing patterns with AI...")
            ai_analysis = self.ai_analyzer.analyze_page_patterns(
                text_mappings, target_url, user_request
            )
            
            if ai_analysis.get('error'):
                self.logger.error(f"AI analysis failed: {ai_analysis['error']}")
                return {"error": ai_analysis['error'], "data": []}
            
            # Step 4: Identify similar pages/elements
            self.logger.info("Identifying similar pages...")
            similar_links = self._find_similar_pages(text_mappings, ai_analysis)
            self.logger.info(f"Found {len(similar_links)} similar pages")
            
            # Step 5: Analyze sample pages to create generic selectors
            self.logger.info("Analyzing sample pages...")
            sample_data = self._analyze_sample_pages(similar_links[:2], user_request)
            
            # Step 6: Generate and validate selectors
            self.logger.info("Generating generic selectors...")
            selector_analysis = self.ai_analyzer.analyze_sample_pages(sample_data, user_request)
            
            if selector_analysis.get('error'):
                self.logger.error(f"Selector generation failed: {selector_analysis['error']}")
                return {"error": selector_analysis['error'], "data": []}
            
            # Step 7: Validate selectors
            validated_selectors = self._validate_selectors(selector_analysis.get('selectors', []))
            
            # Step 8: Scrape all similar pages using validated selectors
            self.logger.info("Scraping all similar pages...")
            scraped_data = self._scrape_all_pages(
                similar_links[:max_similar_pages], 
                validated_selectors
            )
            
            # Compile results
            results = {
                "target_url": target_url,
                "user_request": user_request,
                "ai_analysis": ai_analysis,
                "similar_pages_found": len(similar_links),
                "pages_scraped": len(scraped_data),
                "validated_selectors": validated_selectors,
                "scraped_data": scraped_data,
                "summary": self._create_summary(scraped_data, ai_analysis)
            }
            
            self.logger.info(f"AI scraping completed. Scraped {len(scraped_data)} pages")
            return results
            
        except Exception as e:
            self.logger.error(f"Error during AI scraping: {str(e)}")
            return {"error": str(e), "data": []}
        
        finally:
            self.scraper.close_browser()
    
    @log_function_call
    def analyze_page_only(self, target_url: str, user_request: str) -> Dict[str, Any]:
        """
        Analyze a page without scraping - useful for testing and development
        
        Args:
            target_url: URL to analyze
            user_request: Description of what to look for
            
        Returns:
            Dictionary containing analysis results
        """
        self.logger.info(f"Analyzing page: {target_url}")
        
        try:
            self.scraper.start_browser()
            self.scraper.navigate_to(target_url)
            self.scraper.interactor.wait_for_page_load()
            
            # Get mappings and analyze
            text_mappings = self.scraper.mapper.map_page_elements()
            ai_analysis = self.ai_analyzer.analyze_page_patterns(
                text_mappings, target_url, user_request
            )
            
            # Detect patterns
            patterns = self.pattern_detector.detect_element_patterns(text_mappings)
            
            return {
                "target_url": target_url,
                "elements_found": len(text_mappings),
                "ai_analysis": ai_analysis,
                "pattern_analysis": patterns,
                "similar_elements": ai_analysis.get('similar_elements', []),
                "extraction_strategy": ai_analysis.get('extraction_strategy', '')
            }
            
        except Exception as e:
            self.logger.error(f"Error during page analysis: {str(e)}")
            return {"error": str(e)}
        
        finally:
            self.scraper.close_browser()
    
    def _find_similar_pages(self, text_mappings: Dict[str, Any], 
                          ai_analysis: Dict[str, Any]) -> List[Tuple[str, str]]:
        """Find similar pages based on AI analysis"""
        similar_links = []
        
        # Get target patterns from AI analysis
        target_patterns = ai_analysis.get('patterns', [])
        target_links = ai_analysis.get('target_links', [])
        
        # If AI provided specific links, use those
        if target_links:
            for link in target_links:
                if isinstance(link, str):
                    similar_links.append(("AI Identified", link))
                elif isinstance(link, dict) and 'url' in link:
                    similar_links.append((link.get('text', 'AI Identified'), link['url']))
        
        # Also use pattern detector to find similar links
        if target_patterns:
            # Extract meaningful descriptions from pattern dictionaries
            pattern_descriptions = []
            for pattern in target_patterns[:3]:  # Use first 3 patterns
                if isinstance(pattern, dict):
                    desc = pattern.get('description', '')
                    value = pattern.get('value', '')
                    pattern_type = pattern.get('type', '')
                    # Create a meaningful description
                    if desc:
                        pattern_descriptions.append(desc)
                    elif value:
                        pattern_descriptions.append(f"{pattern_type}: {value}")
                elif isinstance(pattern, str):
                    pattern_descriptions.append(pattern)
            
            pattern_description = ' '.join(pattern_descriptions)
            if pattern_description:
                detected_links = self.ai_analyzer.identify_similar_links(
                    text_mappings, pattern_description
                )
                similar_links.extend(detected_links)
        
        # Remove duplicates while preserving order
        seen_urls = set()
        unique_links = []
        for text, url in similar_links:
            if url not in seen_urls:
                seen_urls.add(url)
                unique_links.append((text, url))
        
        return unique_links
    
    def _analyze_sample_pages(self, sample_links: List[Tuple[str, str]], 
                            user_request: str) -> List[Dict[str, Any]]:
        """Analyze sample pages to understand structure"""
        sample_data = []
        
        for i, (text, url) in enumerate(sample_links):
            self.logger.info(f"Analyzing sample page {i+1}: {url}")
            
            try:
                # Navigate to sample page
                self.scraper.navigate_to(url)
                self.scraper.interactor.wait_for_page_load()
                time.sleep(2)  # Allow page to fully load
                
                # Get mappings for this page
                page_mappings = self.scraper.mapper.map_page_elements()
                
                # Extract relevant data based on user request
                relevant_elements = self._extract_relevant_elements(
                    page_mappings, user_request
                )
                
                page_data = {
                    "url": url,
                    "title": self.scraper.driver.title,
                    "elements_count": len(page_mappings),
                    "relevant_elements": relevant_elements,
                    "page_structure": self._analyze_page_structure(page_mappings)
                }
                
                sample_data.append(page_data)
                
            except Exception as e:
                self.logger.error(f"Error analyzing sample page {url}: {str(e)}")
                continue
        
        return sample_data
    
    def _extract_relevant_elements(self, text_mappings: Dict[str, Any], 
                                 user_request: str) -> List[Dict[str, str]]:
        """Extract elements relevant to user request"""
        relevant_elements = []
        
        # Simple keyword matching - can be enhanced with more AI
        request_keywords = user_request.lower().split()
        
        for text, element in text_mappings.items():
            try:
                text_lower = text.lower()
                
                # Check if text contains relevant keywords
                if any(keyword in text_lower for keyword in request_keywords):
                    element_data = {
                        "text": text[:200],  # Limit text length
                        "tag": element.tag_name,
                        "id": element.get_attribute('id') or '',
                        "class": element.get_attribute('class') or '',
                        "href": element.get_attribute('href') or '' if element.tag_name.lower() == 'a' else ''
                    }
                    relevant_elements.append(element_data)
                    
            except Exception:
                continue
        
        return relevant_elements[:20]  # Limit to first 20 relevant elements
    
    def _analyze_page_structure(self, text_mappings: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the structure of a page"""
        structure = {
            "total_elements": len(text_mappings),
            "tag_distribution": {},
            "common_classes": {},
            "link_count": 0
        }
        
        from collections import Counter
        tag_counter = Counter()
        class_counter = Counter()
        
        for element in text_mappings.values():
            try:
                # Count tags
                tag_counter[element.tag_name.lower()] += 1
                
                # Count classes
                class_attr = element.get_attribute('class')
                if class_attr:
                    classes = class_attr.split()
                    class_counter.update(classes)
                
                # Count links
                if element.tag_name.lower() == 'a':
                    structure["link_count"] += 1
                    
            except Exception:
                continue
        
        structure["tag_distribution"] = dict(tag_counter.most_common(10))
        structure["common_classes"] = dict(class_counter.most_common(10))
        
        return structure
    
    def _validate_selectors(self, selectors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Validate and optimize selectors"""
        validated_selectors = []
        
        for selector_info in selectors:
            try:
                css_selector = selector_info.get('css', '')
                xpath_selector = selector_info.get('xpath', '')
                
                # Test CSS selector if available
                if css_selector:
                    test_result = self.selector_generator.test_selector_robustness(
                        css_selector, self.scraper.driver
                    )
                    
                    if test_result.get('is_reliable', False):
                        validated_selectors.append({
                            "name": selector_info.get('name', 'unnamed'),
                            "selector": css_selector,
                            "type": "css",
                            "attribute": selector_info.get('attribute', 'text'),
                            "description": selector_info.get('description', ''),
                            "robustness_score": test_result.get('robustness_score', 0),
                            "found_elements": test_result.get('found_elements', 0)
                        })
                        continue
                
                # Test XPath selector if CSS failed or not available
                if xpath_selector:
                    test_result = self.selector_generator.test_selector_robustness(
                        xpath_selector, self.scraper.driver
                    )
                    
                    if test_result.get('is_reliable', False):
                        validated_selectors.append({
                            "name": selector_info.get('name', 'unnamed'),
                            "selector": xpath_selector,
                            "type": "xpath",
                            "attribute": selector_info.get('attribute', 'text'),
                            "description": selector_info.get('description', ''),
                            "robustness_score": test_result.get('robustness_score', 0),
                            "found_elements": test_result.get('found_elements', 0)
                        })
                
            except Exception as e:
                self.logger.debug(f"Error validating selector: {str(e)}")
                continue
        
        # Sort by robustness score
        validated_selectors.sort(key=lambda x: x['robustness_score'], reverse=True)
        
        self.logger.info(f"Validated {len(validated_selectors)} selectors")
        return validated_selectors
    
    def _scrape_all_pages(self, similar_links: List[Tuple[str, str]], 
                        validated_selectors: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Scrape all similar pages using validated selectors"""
        scraped_data = []
        
        if not validated_selectors:
            self.logger.warning("No validated selectors available for scraping")
            return scraped_data
        
        for i, (link_text, url) in enumerate(similar_links):
            self.logger.info(f"Scraping page {i+1}/{len(similar_links)}: {url}")
            
            try:
                # Navigate to page
                self.scraper.navigate_to(url)
                self.scraper.interactor.wait_for_page_load()
                time.sleep(1)  # Brief pause
                
                # Extract data using validated selectors
                page_data = {
                    "url": url,
                    "link_text": link_text,
                    "title": self.scraper.driver.title,
                    "extracted_data": {}
                }
                
                for selector_info in validated_selectors:
                    try:
                        selector = selector_info['selector']
                        selector_type = selector_info['type']
                        attribute = selector_info['attribute']
                        name = selector_info['name']
                        
                        # Find elements using selector
                        if selector_type == 'xpath':
                            elements = self.scraper.driver.find_elements("xpath", selector)
                        else:
                            elements = self.scraper.driver.find_elements("css selector", selector)
                        
                        # Extract data from elements
                        extracted_values = []
                        for element in elements[:10]:  # Limit to first 10 matches
                            try:
                                if attribute == 'text':
                                    value = element.text.strip()
                                else:
                                    value = element.get_attribute(attribute)
                                
                                if value:
                                    extracted_values.append(value)
                            except Exception:
                                continue
                        
                        page_data["extracted_data"][name] = extracted_values
                        
                    except Exception as e:
                        self.logger.debug(f"Error using selector {selector_info.get('name', 'unknown')}: {str(e)}")
                        continue
                
                scraped_data.append(page_data)
                
            except Exception as e:
                self.logger.error(f"Error scraping page {url}: {str(e)}")
                continue
        
        return scraped_data
    
    def _create_summary(self, scraped_data: List[Dict[str, Any]], 
                      ai_analysis: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of the scraping results"""
        total_pages = len(scraped_data)
        total_data_points = 0
        
        for page in scraped_data:
            for field_data in page.get("extracted_data", {}).values():
                if isinstance(field_data, list):
                    total_data_points += len(field_data)
        
        summary = {
            "pages_scraped": total_pages,
            "total_data_points": total_data_points,
            "avg_data_per_page": total_data_points / total_pages if total_pages > 0 else 0,
            "extraction_strategy": ai_analysis.get('extraction_strategy', ''),
            "patterns_identified": len(ai_analysis.get('patterns', [])),
            "similar_elements_found": len(ai_analysis.get('similar_elements', []))
        }
        
        return summary
    
    def close(self):
        """Close the scraper and clean up resources"""
        if hasattr(self, 'scraper'):
            self.scraper.close_browser()
        self.logger.info("AI Scraper closed")