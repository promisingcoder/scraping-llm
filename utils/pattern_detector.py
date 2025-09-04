import re
from typing import Dict, List, Tuple, Any, Optional
from collections import Counter, defaultdict
from selenium.webdriver.remote.webelement import WebElement
from .logger import log_function_call, setup_logger


class PatternDetector:
    """Detects patterns in web elements for automated scraping"""
    
    def __init__(self):
        self.logger = setup_logger('pattern_detector')
        self.logger.info("Pattern Detector initialized")
    
    @log_function_call
    def detect_element_patterns(self, text_mappings: Dict[str, WebElement]) -> Dict[str, Any]:
        """
        Detect patterns in element structure and attributes
        
        Args:
            text_mappings: Dictionary mapping text content to WebElements
            
        Returns:
            Dictionary containing detected patterns
        """
        self.logger.info(f"Detecting patterns in {len(text_mappings)} elements")
        
        patterns = {
            "tag_patterns": self._analyze_tag_patterns(text_mappings),
            "class_patterns": self._analyze_class_patterns(text_mappings),
            "id_patterns": self._analyze_id_patterns(text_mappings),
            "link_patterns": self._analyze_link_patterns(text_mappings),
            "text_patterns": self._analyze_text_patterns(text_mappings),
            "structural_patterns": self._analyze_structural_patterns(text_mappings)
        }
        
        self.logger.info("Pattern detection completed")
        return patterns
    
    @log_function_call
    def find_similar_elements(self, text_mappings: Dict[str, WebElement], 
                            target_criteria: Dict[str, Any]) -> List[Tuple[str, WebElement]]:
        """
        Find elements similar to target criteria
        
        Args:
            text_mappings: Dictionary mapping text content to WebElements
            target_criteria: Criteria for similarity matching
            
        Returns:
            List of (text, element) tuples matching criteria
        """
        self.logger.info(f"Finding similar elements based on criteria: {target_criteria}")
        
        similar_elements = []
        
        for text, element in text_mappings.items():
            try:
                if self._matches_criteria(element, text, target_criteria):
                    similar_elements.append((text, element))
            except Exception as e:
                self.logger.debug(f"Error checking element similarity: {str(e)}")
                continue
        
        self.logger.info(f"Found {len(similar_elements)} similar elements")
        return similar_elements
    
    @log_function_call
    def extract_common_selectors(self, elements: List[WebElement]) -> Dict[str, List[str]]:
        """
        Extract common CSS selectors from a list of elements
        
        Args:
            elements: List of WebElements to analyze
            
        Returns:
            Dictionary containing common selectors
        """
        self.logger.info(f"Extracting common selectors from {len(elements)} elements")
        
        selectors = {
            "css_classes": self._extract_common_classes(elements),
            "tag_selectors": self._extract_tag_selectors(elements),
            "attribute_selectors": self._extract_attribute_selectors(elements),
            "xpath_patterns": self._extract_xpath_patterns(elements)
        }
        
        return selectors
    
    @log_function_call
    def validate_selector_genericity(self, selector: str, test_elements: List[WebElement], 
                                   driver) -> Dict[str, Any]:
        """
        Validate if a selector is generic enough to work across similar elements
        
        Args:
            selector: CSS or XPath selector to test
            test_elements: Elements that should match the selector
            driver: WebDriver instance for testing
            
        Returns:
            Dictionary containing validation results
        """
        self.logger.info(f"Validating selector genericity: {selector}")
        
        try:
            # Test the selector
            if selector.startswith('//'):
                # XPath selector
                found_elements = driver.find_elements("xpath", selector)
            else:
                # CSS selector
                found_elements = driver.find_elements("css selector", selector)
            
            # Calculate match rate
            expected_count = len(test_elements)
            found_count = len(found_elements)
            match_rate = min(found_count / expected_count, 1.0) if expected_count > 0 else 0
            
            validation_result = {
                "selector": selector,
                "expected_elements": expected_count,
                "found_elements": found_count,
                "match_rate": match_rate,
                "is_generic": match_rate >= 0.8,  # 80% match rate threshold
                "specificity_score": self._calculate_specificity(selector)
            }
            
            self.logger.info(f"Selector validation: {match_rate:.2%} match rate")
            return validation_result
            
        except Exception as e:
            self.logger.error(f"Error validating selector: {str(e)}")
            return {
                "selector": selector,
                "error": str(e),
                "is_generic": False,
                "match_rate": 0
            }
    
    def _analyze_tag_patterns(self, text_mappings: Dict[str, WebElement]) -> Dict[str, int]:
        """Analyze tag name patterns"""
        tag_counter = Counter()
        
        for element in text_mappings.values():
            try:
                tag_counter[element.tag_name.lower()] += 1
            except Exception:
                continue
        
        return dict(tag_counter.most_common(10))
    
    def _analyze_class_patterns(self, text_mappings: Dict[str, WebElement]) -> Dict[str, int]:
        """Analyze CSS class patterns"""
        class_counter = Counter()
        
        for element in text_mappings.values():
            try:
                class_attr = element.get_attribute('class')
                if class_attr:
                    classes = class_attr.split()
                    for cls in classes:
                        class_counter[cls] += 1
            except Exception:
                continue
        
        return dict(class_counter.most_common(15))
    
    def _analyze_id_patterns(self, text_mappings: Dict[str, WebElement]) -> List[str]:
        """Analyze ID patterns"""
        id_patterns = []
        
        for element in text_mappings.values():
            try:
                element_id = element.get_attribute('id')
                if element_id:
                    # Extract pattern from ID (remove numbers, keep structure)
                    pattern = re.sub(r'\d+', 'X', element_id)
                    if pattern not in id_patterns:
                        id_patterns.append(pattern)
            except Exception:
                continue
        
        return id_patterns[:10]
    
    def _analyze_link_patterns(self, text_mappings: Dict[str, WebElement]) -> Dict[str, Any]:
        """Analyze link patterns"""
        link_patterns = {
            "internal_links": [],
            "external_links": [],
            "relative_links": [],
            "common_link_classes": Counter()
        }
        
        for element in text_mappings.values():
            try:
                if element.tag_name.lower() == 'a':
                    href = element.get_attribute('href')
                    if href:
                        if href.startswith('http'):
                            if 'brazoslandcompany.com' in href:  # Adjust for target domain
                                link_patterns["internal_links"].append(href)
                            else:
                                link_patterns["external_links"].append(href)
                        else:
                            link_patterns["relative_links"].append(href)
                        
                        # Analyze link classes
                        class_attr = element.get_attribute('class')
                        if class_attr:
                            for cls in class_attr.split():
                                link_patterns["common_link_classes"][cls] += 1
            except Exception:
                continue
        
        # Convert Counter to dict and limit results
        link_patterns["common_link_classes"] = dict(link_patterns["common_link_classes"].most_common(10))
        link_patterns["internal_links"] = link_patterns["internal_links"][:20]
        link_patterns["external_links"] = link_patterns["external_links"][:10]
        link_patterns["relative_links"] = link_patterns["relative_links"][:20]
        
        return link_patterns
    
    def _analyze_text_patterns(self, text_mappings: Dict[str, WebElement]) -> Dict[str, Any]:
        """Analyze text content patterns"""
        text_patterns = {
            "common_words": Counter(),
            "text_lengths": [],
            "numeric_patterns": [],
            "currency_patterns": []
        }
        
        for text in text_mappings.keys():
            try:
                # Word frequency
                words = re.findall(r'\b\w+\b', text.lower())
                text_patterns["common_words"].update(words)
                
                # Text length
                text_patterns["text_lengths"].append(len(text))
                
                # Numeric patterns
                numbers = re.findall(r'\d+(?:\.\d+)?', text)
                text_patterns["numeric_patterns"].extend(numbers)
                
                # Currency patterns
                currency = re.findall(r'\$[\d,]+(?:\.\d{2})?', text)
                text_patterns["currency_patterns"].extend(currency)
                
            except Exception:
                continue
        
        # Process results
        text_patterns["common_words"] = dict(text_patterns["common_words"].most_common(20))
        text_patterns["avg_text_length"] = sum(text_patterns["text_lengths"]) / len(text_patterns["text_lengths"]) if text_patterns["text_lengths"] else 0
        text_patterns["numeric_patterns"] = list(set(text_patterns["numeric_patterns"]))[:10]
        text_patterns["currency_patterns"] = list(set(text_patterns["currency_patterns"]))[:10]
        
        return text_patterns
    
    def _analyze_structural_patterns(self, text_mappings: Dict[str, WebElement]) -> Dict[str, Any]:
        """Analyze structural patterns in elements"""
        structural_patterns = {
            "parent_child_relationships": defaultdict(list),
            "sibling_patterns": [],
            "nesting_levels": Counter()
        }
        
        for element in text_mappings.values():
            try:
                # Parent-child relationships
                parent = element.find_element("xpath", "..")
                parent_tag = parent.tag_name.lower()
                child_tag = element.tag_name.lower()
                structural_patterns["parent_child_relationships"][parent_tag].append(child_tag)
                
                # Calculate nesting level (approximate)
                xpath = element.get_attribute('xpath') or ''
                nesting_level = xpath.count('/') if xpath else 0
                structural_patterns["nesting_levels"][nesting_level] += 1
                
            except Exception:
                continue
        
        # Process results
        structural_patterns["parent_child_relationships"] = dict(structural_patterns["parent_child_relationships"])
        structural_patterns["nesting_levels"] = dict(structural_patterns["nesting_levels"])
        
        return structural_patterns
    
    def _matches_criteria(self, element: WebElement, text: str, criteria: Dict[str, Any]) -> bool:
        """Check if element matches given criteria"""
        try:
            # Tag matching
            if 'tag' in criteria:
                if element.tag_name.lower() != criteria['tag'].lower():
                    return False
            
            # Class matching
            if 'classes' in criteria:
                element_classes = element.get_attribute('class') or ''
                for required_class in criteria['classes']:
                    if required_class not in element_classes:
                        return False
            
            # Text pattern matching
            if 'text_pattern' in criteria:
                pattern = criteria['text_pattern']
                if not re.search(pattern, text, re.IGNORECASE):
                    return False
            
            # Attribute matching
            if 'attributes' in criteria:
                for attr_name, attr_value in criteria['attributes'].items():
                    element_attr = element.get_attribute(attr_name)
                    if element_attr != attr_value:
                        return False
            
            return True
            
        except Exception:
            return False
    
    def _extract_common_classes(self, elements: List[WebElement]) -> List[str]:
        """Extract common CSS classes from elements"""
        class_counter = Counter()
        
        for element in elements:
            try:
                class_attr = element.get_attribute('class')
                if class_attr:
                    classes = class_attr.split()
                    class_counter.update(classes)
            except Exception:
                continue
        
        # Return classes that appear in at least 50% of elements
        min_frequency = len(elements) * 0.5
        return [cls for cls, count in class_counter.items() if count >= min_frequency]
    
    def _extract_tag_selectors(self, elements: List[WebElement]) -> List[str]:
        """Extract tag-based selectors"""
        tag_counter = Counter()
        
        for element in elements:
            try:
                tag_counter[element.tag_name.lower()] += 1
            except Exception:
                continue
        
        return [tag for tag, count in tag_counter.most_common(5)]
    
    def _extract_attribute_selectors(self, elements: List[WebElement]) -> List[str]:
        """Extract attribute-based selectors"""
        attribute_selectors = []
        
        # Common attributes to check
        common_attrs = ['id', 'class', 'data-*', 'role', 'type']
        
        for attr in common_attrs:
            attr_values = Counter()
            for element in elements:
                try:
                    if attr == 'data-*':
                        # Check for data attributes
                        attrs = element.get_property('attributes')
                        if attrs:
                            for a in attrs:
                                if a.get('name', '').startswith('data-'):
                                    attr_values[f"[{a['name']}='{a['value']}']"] += 1
                    else:
                        value = element.get_attribute(attr)
                        if value:
                            attr_values[f"[{attr}='{value}']"] += 1
                except Exception:
                    continue
            
            # Add selectors that appear in multiple elements
            for selector, count in attr_values.items():
                if count > 1:
                    attribute_selectors.append(selector)
        
        return attribute_selectors[:10]
    
    def _extract_xpath_patterns(self, elements: List[WebElement]) -> List[str]:
        """Extract XPath patterns from elements"""
        xpath_patterns = []
        
        for element in elements:
            try:
                # Generate relative XPath patterns
                tag = element.tag_name.lower()
                class_attr = element.get_attribute('class')
                
                if class_attr:
                    # XPath with class
                    classes = class_attr.split()
                    for cls in classes:
                        pattern = f"//{tag}[contains(@class, '{cls}')]"
                        if pattern not in xpath_patterns:
                            xpath_patterns.append(pattern)
                
                # Simple tag XPath
                simple_pattern = f"//{tag}"
                if simple_pattern not in xpath_patterns:
                    xpath_patterns.append(simple_pattern)
                    
            except Exception:
                continue
        
        return xpath_patterns[:10]
    
    def _calculate_specificity(self, selector: str) -> int:
        """Calculate CSS selector specificity score"""
        specificity = 0
        
        # Count IDs
        specificity += selector.count('#') * 100
        
        # Count classes and attributes
        specificity += selector.count('.') * 10
        specificity += selector.count('[') * 10
        
        # Count elements
        # Simple approximation - count words that could be tag names
        tag_pattern = r'\b(?:div|span|a|p|h[1-6]|ul|li|table|tr|td|th|form|input|button)\b'
        specificity += len(re.findall(tag_pattern, selector, re.IGNORECASE))
        
        return specificity