import re
import logging
from typing import Dict, List, Optional, Set, Tuple, Union
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.common.by import By
from selenium.common.exceptions import StaleElementReferenceException, NoSuchElementException
from bs4 import BeautifulSoup, Comment
from .logger import log_function_call, setup_logger

class ElementMapper:
    """Maps visible text content to their corresponding web elements"""
    
    # Elements to ignore completely
    IGNORED_TAGS = {
        'script', 'style', 'meta', 'head', 'title', 'link', 'noscript',
        'template', 'svg', 'path', 'defs', 'clipPath', 'mask', 'pattern',
        'marker', 'symbol', 'use', 'foreignObject'
    }
    
    # Elements that typically contain non-essential content
    LOW_PRIORITY_TAGS = {
        'footer', 'aside', 'nav', 'header', 'advertisement', 'ads'
    }
    
    # Interactive elements that are important to map
    INTERACTIVE_TAGS = {
        'button', 'input', 'select', 'textarea', 'a', 'label', 
        'option', 'checkbox', 'radio'
    }
    
    # Content elements that may contain useful text
    CONTENT_TAGS = {
        'p', 'span', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
        'li', 'td', 'th', 'strong', 'em', 'b', 'i', 'u', 'mark'
    }
    
    def __init__(self, driver: WebDriver, min_text_length: int = 2, max_text_length: int = 200):
        """Initialize the ElementMapper
        
        Args:
            driver: Selenium WebDriver instance
            min_text_length: Minimum text length to consider
            max_text_length: Maximum text length to consider
        """
        self.driver = driver
        self.min_text_length = min_text_length
        self.max_text_length = max_text_length
        self.logger = setup_logger('element_mapper')
        
        # Cache for element mappings
        self._text_to_element_cache: Dict[str, WebElement] = {}
        self._element_to_text_cache: Dict[str, str] = {}
        
        self.logger.info(f"ElementMapper initialized with text length range: {min_text_length}-{max_text_length}")
    
    @log_function_call
    def clear_cache(self):
        """Clear the internal caches"""
        self._text_to_element_cache.clear()
        self._element_to_text_cache.clear()
        self.logger.debug("Element mapping caches cleared")
    
    @log_function_call
    def is_element_visible(self, element: WebElement) -> bool:
        """Check if an element is visible and interactable
        
        Args:
            element: WebElement to check
            
        Returns:
            True if element is visible, False otherwise
        """
        try:
            # Basic visibility checks
            if not element.is_displayed() or not element.is_enabled():
                return False
            
            # Check element dimensions
            size = element.size
            if size['width'] <= 0 or size['height'] <= 0:
                return False
            
            # Check if element is in viewport
            location = element.location
            window_size = self.driver.get_window_size()
            
            if (location['x'] < 0 or location['y'] < 0 or 
                location['x'] > window_size['width'] or 
                location['y'] > window_size['height']):
                return False
            
            # Check CSS visibility properties
            visibility = element.value_of_css_property('visibility')
            display = element.value_of_css_property('display')
            opacity = element.value_of_css_property('opacity')
            
            if (visibility == 'hidden' or display == 'none' or 
                (opacity and float(opacity) == 0)):
                return False
            
            return True
            
        except (StaleElementReferenceException, NoSuchElementException):
            return False
        except Exception as e:
            self.logger.debug(f"Error checking element visibility: {str(e)}")
            return False
    
    @log_function_call
    def clean_text(self, text: str) -> str:
        """Clean and normalize text content
        
        Args:
            text: Raw text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove extra whitespace and normalize
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Remove special characters that might interfere with mapping
        text = re.sub(r'[\r\n\t]', ' ', text)
        
        # Remove leading/trailing punctuation that doesn't add meaning
        text = re.sub(r'^[\s\-_•·]+|[\s\-_•·]+$', '', text)
        
        return text
    
    @log_function_call
    def should_ignore_element(self, element: WebElement) -> bool:
        """Determine if an element should be ignored
        
        Args:
            element: WebElement to check
            
        Returns:
            True if element should be ignored, False otherwise
        """
        try:
            tag_name = element.tag_name.lower()
            
            # Always ignore certain tags
            if tag_name in self.IGNORED_TAGS:
                return True
            
            # Check for hidden or invisible elements
            if not self.is_element_visible(element):
                return True
            
            # Check for elements with certain classes or IDs that indicate non-essential content
            class_attr = element.get_attribute('class') or ''
            id_attr = element.get_attribute('id') or ''
            
            ignore_patterns = [
                'hidden', 'invisible', 'sr-only', 'screen-reader',
                'advertisement', 'ads', 'popup', 'modal-backdrop',
                'loading', 'spinner', 'placeholder'
            ]
            
            combined_attrs = f"{class_attr} {id_attr}".lower()
            if any(pattern in combined_attrs for pattern in ignore_patterns):
                return True
            
            # Check for elements with aria-hidden="true"
            aria_hidden = element.get_attribute('aria-hidden')
            if aria_hidden == 'true':
                return True
            
            return False
            
        except StaleElementReferenceException:
            self.logger.debug("Stale element reference during ignore check")
            return True  # If element is stale, ignore it
        except Exception as e:
            self.logger.debug(f"Error checking if element should be ignored: {str(e)}")
            return True  # If we can't determine, err on the side of ignoring
    
    @log_function_call
    def extract_element_text(self, element: WebElement) -> Optional[str]:
        """Extract meaningful text from an element
        
        Args:
            element: WebElement to extract text from
            
        Returns:
            Extracted text or None if no meaningful text found
        """
        try:
            # Get different types of text content
            visible_text = element.text.strip()
            
            # For input elements, get value or placeholder
            tag_name = element.tag_name.lower()
            if tag_name in ['input', 'textarea']:
                value = element.get_attribute('value') or ''
                placeholder = element.get_attribute('placeholder') or ''
                visible_text = value or placeholder or visible_text
        
        except StaleElementReferenceException:
            self.logger.debug("Stale element reference during text extraction")
            return None
        except Exception as e:
            self.logger.debug(f"Error extracting text from element: {str(e)}")
            return None
        
        try:
            # For images, get alt text
            if tag_name == 'img':
                alt_text = element.get_attribute('alt') or ''
                title_text = element.get_attribute('title') or ''
                visible_text = alt_text or title_text or visible_text
            
            # For links, include href if no text
            elif tag_name == 'a' and not visible_text:
                href = element.get_attribute('href') or ''
                if href and not href.startswith('javascript:'):
                    visible_text = href
            
            # Clean the text
            cleaned_text = self.clean_text(visible_text)
            
            # Check if text meets length requirements
            if (len(cleaned_text) < self.min_text_length or 
                len(cleaned_text) > self.max_text_length):
                return None
            
            # Avoid purely numeric or single character texts unless they're interactive
            if (len(cleaned_text) <= 2 and 
                tag_name not in self.INTERACTIVE_TAGS and
                cleaned_text.isdigit()):
                return None
            
            return cleaned_text
            
        except StaleElementReferenceException:
            self.logger.debug("Stale element reference during text processing")
            return None
        except Exception as e:
            self.logger.debug(f"Error processing element text: {str(e)}")
            return None
    
    @log_function_call
    def get_element_priority(self, element: WebElement) -> int:
        """Get priority score for an element (higher = more important)
        
        Args:
            element: WebElement to score
            
        Returns:
            Priority score (0-100)
        """
        try:
            tag_name = element.tag_name.lower()
            priority = 50  # Base priority
            
            # Interactive elements get higher priority
            if tag_name in self.INTERACTIVE_TAGS:
                priority += 30
            
            # Content elements get medium priority
            elif tag_name in self.CONTENT_TAGS:
                priority += 10
            
            # Low priority elements
            elif tag_name in self.LOW_PRIORITY_TAGS:
                priority -= 20
            
            # Boost priority for elements with certain attributes
            role = element.get_attribute('role') or ''
            if role in ['button', 'link', 'menuitem', 'tab']:
                priority += 20
            
            # Boost for elements with click handlers
            onclick = element.get_attribute('onclick') or ''
            if onclick:
                priority += 15
            
            # Reduce priority for very small elements
            size = element.size
            if size['width'] < 20 or size['height'] < 20:
                priority -= 10
            
            return max(0, min(100, priority))
            
        except StaleElementReferenceException:
            self.logger.debug("Stale element reference during priority calculation")
            return 0
        except Exception as e:
            self.logger.debug(f"Error calculating element priority: {str(e)}")
            return 0
    
    @log_function_call
    def map_page_elements(self, refresh_cache: bool = False) -> Dict[str, WebElement]:
        """Create a mapping of visible text to web elements
        
        Args:
            refresh_cache: Whether to refresh the cache
            
        Returns:
            Dictionary mapping text content to WebElements
        """
        if not refresh_cache and self._text_to_element_cache:
            self.logger.debug("Returning cached element mappings")
            return self._text_to_element_cache.copy()
        
        self.logger.info("Starting page element mapping")
        self.clear_cache()
        
        text_to_element = {}
        processed_texts = set()
        
        try:
            # Get all elements on the page
            all_elements = self.driver.find_elements(By.XPATH, "//*")
            self.logger.debug(f"Found {len(all_elements)} total elements on page")
            
            # Process elements with priority sorting
            element_priorities = []
            for element in all_elements:
                if not self.should_ignore_element(element):
                    priority = self.get_element_priority(element)
                    element_priorities.append((priority, element))
            
            # Sort by priority (highest first)
            element_priorities.sort(key=lambda x: x[0], reverse=True)
            self.logger.debug(f"Processing {len(element_priorities)} visible elements")
            
            for priority, element in element_priorities:
                try:
                    text = self.extract_element_text(element)
                    if not text:
                        continue
                    
                    # Avoid duplicate texts (keep highest priority)
                    if text in processed_texts:
                        continue
                    
                    # Store the mapping
                    text_to_element[text] = element
                    processed_texts.add(text)
                    
                    # Cache element ID for reverse lookup
                    element_id = element.get_attribute('id') or f"element_{len(self._element_to_text_cache)}"
                    self._element_to_text_cache[element_id] = text
                    
                    self.logger.debug(f"Mapped text '{text[:50]}...' to element (priority: {priority})")
                    
                except StaleElementReferenceException:
                    self.logger.debug("Skipped stale element")
                    continue
                except Exception as e:
                    self.logger.debug(f"Error processing element: {str(e)}")
                    continue
            
            # Cache the results
            self._text_to_element_cache = text_to_element.copy()
            
            self.logger.info(f"Element mapping completed. Mapped {len(text_to_element)} text-element pairs")
            return text_to_element
            
        except Exception as e:
            self.logger.error(f"Error during element mapping: {str(e)}")
            return {}
    
    @log_function_call
    def find_element_by_text(self, text: str, partial_match: bool = True, 
                           case_sensitive: bool = False) -> Optional[WebElement]:
        """Find an element by its text content
        
        Args:
            text: Text to search for
            partial_match: Whether to allow partial text matches
            case_sensitive: Whether to use case-sensitive matching
            
        Returns:
            WebElement if found, None otherwise
        """
        self.logger.debug(f"Searching for element with text: '{text}'")
        
        # Ensure we have current mappings
        mappings = self.map_page_elements()
        
        if not case_sensitive:
            text = text.lower()
        
        # Try exact match first
        for mapped_text, element in mappings.items():
            compare_text = mapped_text if case_sensitive else mapped_text.lower()
            
            if compare_text == text:
                self.logger.debug(f"Found exact match for text: '{text}'")
                return element
        
        # Try partial match if enabled
        if partial_match:
            for mapped_text, element in mappings.items():
                compare_text = mapped_text if case_sensitive else mapped_text.lower()
                
                if text in compare_text or compare_text in text:
                    self.logger.debug(f"Found partial match for text: '{text}' in '{mapped_text}'")
                    return element
        
        self.logger.debug(f"No element found for text: '{text}'")
        return None
    
    @log_function_call
    def get_all_text_mappings(self) -> Dict[str, str]:
        """Get all text mappings with element information
        
        Returns:
            Dictionary with text as keys and element info as values
        """
        mappings = self.map_page_elements()
        result = {}
        
        for text, element in mappings.items():
            try:
                tag_name = element.tag_name
                element_id = element.get_attribute('id') or 'no-id'
                class_name = element.get_attribute('class') or 'no-class'
                
                element_info = f"{tag_name}#{element_id}.{class_name}"
                result[text] = element_info
                
            except Exception as e:
                self.logger.debug(f"Error getting element info: {str(e)}")
                result[text] = "unknown-element"
        
        return result
    
    @log_function_call
    def search_elements_by_pattern(self, pattern: str, use_regex: bool = False) -> List[Tuple[str, WebElement]]:
        """Search for elements matching a text pattern
        
        Args:
            pattern: Search pattern
            use_regex: Whether to treat pattern as regex
            
        Returns:
            List of (text, element) tuples matching the pattern
        """
        self.logger.debug(f"Searching elements by pattern: '{pattern}' (regex: {use_regex})")
        
        mappings = self.map_page_elements()
        matches = []
        
        for text, element in mappings.items():
            try:
                if use_regex:
                    if re.search(pattern, text, re.IGNORECASE):
                        matches.append((text, element))
                else:
                    if pattern.lower() in text.lower():
                        matches.append((text, element))
            except Exception as e:
                self.logger.debug(f"Error matching pattern: {str(e)}")
                continue
        
        self.logger.debug(f"Found {len(matches)} elements matching pattern")
        return matches