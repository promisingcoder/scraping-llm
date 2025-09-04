import os
import json
import re
from typing import Dict, List, Optional, Tuple, Any
from openai import OpenAI
from selenium.webdriver.remote.webelement import WebElement
from .logger import log_function_call, setup_logger


class AIAnalyzer:
    """AI-powered analyzer for identifying patterns in web elements using OpenAI GPT-4o"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the AI analyzer
        
        Args:
            api_key: OpenAI API key. If None, will try to get from environment variable
        """
        self.logger = setup_logger('ai_analyzer')
        
        # Get API key from parameter or environment
        self.api_key = api_key or os.getenv('OPENAI_API_KEY')
        if not self.api_key:
            raise ValueError("OpenAI API key not provided. Set OPENAI_API_KEY environment variable or pass api_key parameter.")
        
        # Initialize OpenAI client
        self.client = OpenAI(api_key=self.api_key)
        self.logger.info("AI Analyzer initialized with OpenAI GPT-4o")
    
    @log_function_call
    def analyze_page_patterns(self, text_mappings: Dict[str, WebElement], 
                            target_url: str, user_request: str) -> Dict[str, Any]:
        """
        Analyze text-to-element mappings to identify patterns and similar elements
        
        Args:
            text_mappings: Dictionary mapping text content to WebElements
            target_url: The URL being analyzed
            user_request: User's description of what they want to extract
            
        Returns:
            Dictionary containing analysis results with identified patterns
        """
        self.logger.info(f"Analyzing patterns for URL: {target_url}")
        self.logger.info(f"User request: {user_request}")
        
        # Prepare element data for AI analysis
        element_data = self._prepare_element_data(text_mappings)
        
        # Create prompt for pattern analysis
        prompt = self._create_pattern_analysis_prompt(element_data, target_url, user_request)
        
        try:
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert web scraping analyst. Analyze web page elements to identify patterns and similar structures that can be scraped systematically."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=2000
            )
            
            # Parse AI response
            ai_response = response.choices[0].message.content
            analysis_result = self._parse_ai_response(ai_response)
            
            self.logger.info(f"AI analysis completed. Found {len(analysis_result.get('similar_elements', []))} similar elements")
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"Error during AI analysis: {str(e)}")
            return {"error": str(e), "similar_elements": [], "patterns": []}
    
    @log_function_call
    def identify_similar_links(self, text_mappings: Dict[str, WebElement], 
                             target_pattern: str) -> List[Tuple[str, str]]:
        """
        Identify links to similar pages based on the target pattern
        
        Args:
            text_mappings: Dictionary mapping text content to WebElements
            target_pattern: Pattern description from AI analysis
            
        Returns:
            List of (text, url) tuples for similar pages
        """
        self.logger.info(f"Identifying similar links for pattern: {target_pattern}")
        
        similar_links = []
        
        for text, element in text_mappings.items():
            try:
                if element.tag_name.lower() == 'a':
                    href = element.get_attribute('href')
                    if href and self._is_similar_link(text, href, target_pattern):
                        similar_links.append((text, href))
                        self.logger.debug(f"Found similar link: {text} -> {href}")
            except Exception as e:
                self.logger.debug(f"Error checking element: {str(e)}")
                continue
        
        self.logger.info(f"Found {len(similar_links)} similar links")
        return similar_links[:10]  # Limit to first 10 for efficiency
    
    @log_function_call
    def analyze_sample_pages(self, sample_data: List[Dict[str, Any]], 
                           user_request: str) -> Dict[str, Any]:
        """
        Analyze sample pages to create generic selectors
        
        Args:
            sample_data: List of dictionaries containing page data from sample pages
            user_request: User's extraction request
            
        Returns:
            Dictionary containing generic selectors and extraction patterns
        """
        self.logger.info(f"Analyzing {len(sample_data)} sample pages for selector generation")
        
        # Prepare sample data for AI analysis
        prompt = self._create_selector_generation_prompt(sample_data, user_request)
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert at creating robust CSS and XPath selectors for web scraping. Analyze sample page data to create generic selectors that work across similar pages."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=1500
            )
            
            ai_response = response.choices[0].message.content
            selector_result = self._parse_selector_response(ai_response)
            
            self.logger.info(f"Generated {len(selector_result.get('selectors', []))} generic selectors")
            return selector_result
            
        except Exception as e:
            self.logger.error(f"Error during selector generation: {str(e)}")
            return {"error": str(e), "selectors": [], "extraction_plan": ""}
    
    def _prepare_element_data(self, text_mappings: Dict[str, WebElement]) -> List[Dict[str, str]]:
        """Prepare element data for AI analysis"""
        element_data = []
        
        for text, element in text_mappings.items():
            try:
                element_info = {
                    "text": text[:200],  # Limit text length
                    "tag": element.tag_name,
                    "id": element.get_attribute('id') or '',
                    "class": element.get_attribute('class') or '',
                    "href": element.get_attribute('href') or '' if element.tag_name.lower() == 'a' else ''
                }
                element_data.append(element_info)
            except Exception as e:
                self.logger.debug(f"Error preparing element data: {str(e)}")
                continue
        
        return element_data[:50]  # Limit to first 50 elements for API efficiency
    
    def _create_pattern_analysis_prompt(self, element_data: List[Dict[str, str]], 
                                      target_url: str, user_request: str) -> str:
        """Create prompt for pattern analysis"""
        return f"""
You are an expert web scraper analyzing a webpage to help extract information based on a user's request.

URL: {target_url}
User Request: {user_request}

Page Elements:
{json.dumps(element_data, indent=2)}

Your task is to:
1. Identify which elements on this page are most relevant to the user's request
2. Find patterns that could help identify similar elements on other pages
3. Locate links that likely lead to pages with similar content structure
4. Create generic key-value selector mappings for automated scraping
5. Determine what makes these elements similar (structure, classes, attributes, etc.)

Be intelligent and contextual in your analysis. Consider:
- The semantic meaning of the text content
- The structural patterns in the HTML
- The likely purpose of different page sections
- What the user is actually trying to extract
- How to create generic selectors that work across similar pages

Respond in JSON format with:
{{
    "similar_elements": [
        {{
            "text": "element text",
            "element_info": "element details",
            "relevance_score": 0.9,
            "reason": "detailed explanation of why this element matches the user's request"
        }}
    ],
    "patterns": [
        {{
            "type": "css_class|tag|attribute|structure",
            "value": "pattern value",
            "frequency": 5,
            "description": "what this pattern represents and why it's useful"
        }}
    ],
    "target_links": [
        {{
            "text": "link text",
            "href": "link url",
            "confidence": 0.8,
            "reason": "why this link likely leads to similar content"
        }}
    ],
    "common_attributes": ["list of common CSS classes, IDs, or tag patterns"],
    "generic_selectors": {{
        "container": "CSS selector for main content container",
        "title": "CSS selector for title/heading",
        "price": "CSS selector for price information",
        "description": "CSS selector for description text",
        "link": "CSS selector for navigation links",
        "image": "CSS selector for images",
        "metadata": "CSS selector for additional metadata"
    }},
    "selector_mappings": {{
        "primary_data": {{
            "selector": "most reliable CSS selector for main data",
            "attribute": "text|href|src|data-*",
            "description": "what this selector extracts"
        }},
        "secondary_data": {{
            "selector": "CSS selector for secondary information",
            "attribute": "text|href|src|data-*",
            "description": "what this selector extracts"
        }}
    }},
    "extraction_strategy": "overall strategy for extracting the requested information from similar pages"
}}
"""
    
    def _create_selector_generation_prompt(self, sample_data: List[Dict[str, Any]], 
                                         user_request: str) -> str:
        """Create prompt for selector generation"""
        samples_text = "\n\n".join([
            f"Sample {i+1} from {data.get('url', 'unknown')}:\n{json.dumps(data.get('relevant_elements', []), indent=2)}"
            for i, data in enumerate(sample_data)
        ])
        
        return f"""
You are an expert web scraper tasked with creating robust, generic selectors for data extraction.

User Request: {user_request}

Sample Pages Analysis:
{samples_text}

Your goal is to create CSS and XPath selectors that can reliably extract the requested information from all similar pages, not just these samples.

Analyze the samples intelligently:
1. Identify the common structural patterns across all samples
2. Find the most stable attributes (classes, IDs, data attributes)
3. Understand the semantic meaning of the content structure
4. Consider how the page layout might vary while maintaining core patterns
5. Think about what makes these elements unique and identifiable

Create selectors that are:
- Generic enough to work on similar pages
- Specific enough to avoid false matches
- Robust against minor layout changes
- Hierarchical (from most specific to most general)

Provide your response in JSON format:
{{
    "primary_selectors": [
        {{
            "name": "clear description of what this extracts",
            "css": "primary CSS selector",
            "xpath": "primary XPath selector",
            "confidence": 0.9,
            "reasoning": "detailed explanation of why this selector is reliable",
            "target_attribute": "text|href|src|data-*|etc"
        }}
    ],
    "fallback_selectors": [
        {{
            "name": "fallback description",
            "css": "fallback CSS selector",
            "xpath": "fallback XPath selector",
            "confidence": 0.7,
            "reasoning": "when and why to use this fallback"
        }}
    ],
    "validation_strategy": "comprehensive strategy for testing selector reliability",
    "extraction_notes": "important considerations for using these selectors"
}}
"""
    
    def _parse_ai_response(self, response: str) -> Dict[str, Any]:
        """Parse AI response for pattern analysis"""
        try:
            # Try to extract JSON from response
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            else:
                # Fallback parsing if no JSON found
                return {
                    "similar_elements": [],
                    "patterns": [],
                    "target_links": [],
                    "common_attributes": [],
                    "generic_selectors": {},
                    "selector_mappings": {},
                    "extraction_strategy": response
                }
        except json.JSONDecodeError:
            self.logger.warning("Failed to parse AI response as JSON")
            return {
                "similar_elements": [],
                "patterns": [],
                "target_links": [],
                "common_attributes": [],
                "generic_selectors": {},
                "selector_mappings": {},
                "extraction_strategy": response
            }
    
    def _parse_selector_response(self, response: str) -> Dict[str, Any]:
        """Parse AI response for selector generation"""
        try:
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                parsed_response = json.loads(json_match.group())
                
                # Convert the response format to match expected structure
                selectors = []
                
                # Add primary selectors
                primary_selectors = parsed_response.get('primary_selectors', [])
                for selector in primary_selectors:
                    selectors.append({
                        'name': selector.get('name', ''),
                        'css': selector.get('css', ''),
                        'xpath': selector.get('xpath', ''),
                        'confidence': selector.get('confidence', 0.8),
                        'type': 'primary',
                        'target_attribute': selector.get('target_attribute', 'text')
                    })
                
                # Add fallback selectors
                fallback_selectors = parsed_response.get('fallback_selectors', [])
                for selector in fallback_selectors:
                    selectors.append({
                        'name': selector.get('name', ''),
                        'css': selector.get('css', ''),
                        'xpath': selector.get('xpath', ''),
                        'confidence': selector.get('confidence', 0.6),
                        'type': 'fallback',
                        'target_attribute': selector.get('target_attribute', 'text')
                    })
                
                return {
                    "selectors": selectors,
                    "extraction_plan": parsed_response.get('extraction_notes', ''),
                    "validation_strategy": parsed_response.get('validation_strategy', '')
                }
            else:
                return {
                    "selectors": [],
                    "extraction_plan": response,
                    "validation_strategy": ""
                }
        except json.JSONDecodeError:
            self.logger.warning("Failed to parse selector response as JSON")
            return {
                "selectors": [],
                "extraction_plan": response,
                "validation_strategy": ""
            }
    
    def _is_similar_link(self, text: str, href: str, pattern: str) -> bool:
        """Check if a link is similar based on the pattern using AI analysis"""
        try:
            # Use AI to determine if this link is similar to the pattern
            prompt = f"""
Analyze if this link is similar to the target pattern:

Link Text: "{text}"
Link URL: "{href}"
Target Pattern: "{pattern}"

Does this link lead to a page that would be similar to what the user is looking for?
Respond with only "YES" or "NO".
"""
            
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing web page links and patterns. Be precise and conservative in your analysis."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=10,
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip().upper()
            return result == "YES"
            
        except Exception as e:
            self.logger.debug(f"Error in AI link analysis: {str(e)}")
            # Fallback to simple keyword matching if AI fails
            text_lower = text.lower()
            href_lower = href.lower()
            pattern_lower = pattern.lower()
            pattern_keywords = pattern_lower.split()
            return any(keyword in text_lower or keyword in href_lower for keyword in pattern_keywords)