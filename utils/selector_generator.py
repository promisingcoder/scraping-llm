import re
from typing import Dict, List, Tuple, Any, Optional
from collections import Counter
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.common.by import By
from .logger import log_function_call, setup_logger


class SelectorGenerator:
    """Generates robust CSS and XPath selectors for web scraping"""
    
    def __init__(self):
        self.logger = setup_logger('selector_generator')
        self.logger.info("Selector Generator initialized")
    
    @log_function_call
    def generate_selectors(self, elements: List[WebElement], 
                         target_attributes: List[str] = None) -> Dict[str, Any]:
        """
        Generate multiple selector strategies for a list of elements
        
        Args:
            elements: List of WebElements to create selectors for
            target_attributes: List of attributes to extract (e.g., ['text', 'href', 'src'])
            
        Returns:
            Dictionary containing various selector strategies
        """
        self.logger.info(f"Generating selectors for {len(elements)} elements")
        
        if not elements:
            return {"selectors": [], "strategies": []}
        
        target_attributes = target_attributes or ['text']
        
        selectors = {
            "primary_selectors": self._generate_primary_selectors(elements),
            "fallback_selectors": self._generate_fallback_selectors(elements),
            "attribute_selectors": self._generate_attribute_selectors(elements),
            "xpath_selectors": self._generate_xpath_selectors(elements),
            "combined_selectors": self._generate_combined_selectors(elements),
            "extraction_plan": self._create_extraction_plan(elements, target_attributes)
        }
        
        self.logger.info(f"Generated {len(selectors['primary_selectors'])} primary selectors")
        return selectors
    
    @log_function_call
    def test_selector_robustness(self, selector: str, driver, 
                               expected_count: int = None) -> Dict[str, Any]:
        """
        Test selector robustness and reliability
        
        Args:
            selector: CSS or XPath selector to test
            driver: WebDriver instance
            expected_count: Expected number of elements to find
            
        Returns:
            Dictionary containing test results
        """
        self.logger.info(f"Testing selector robustness: {selector}")
        
        try:
            # Determine selector type and find elements
            if selector.startswith('//'):
                elements = driver.find_elements(By.XPATH, selector)
            else:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
            
            found_count = len(elements)
            
            # Calculate robustness metrics
            robustness_score = self._calculate_robustness_score(selector, found_count, expected_count)
            specificity_score = self._calculate_specificity_score(selector)
            
            test_result = {
                "selector": selector,
                "found_elements": found_count,
                "expected_elements": expected_count,
                "robustness_score": robustness_score,
                "specificity_score": specificity_score,
                "is_reliable": robustness_score >= 0.8,
                "performance_rating": self._rate_performance(robustness_score, specificity_score)
            }
            
            self.logger.info(f"Selector test completed: {robustness_score:.2f} robustness score")
            return test_result
            
        except Exception as e:
            self.logger.error(f"Error testing selector: {str(e)}")
            return {
                "selector": selector,
                "error": str(e),
                "is_reliable": False,
                "robustness_score": 0
            }
    
    @log_function_call
    def optimize_selectors(self, selectors: List[str], driver, 
                         validation_elements: List[WebElement] = None) -> List[Dict[str, Any]]:
        """
        Optimize and rank selectors by performance
        
        Args:
            selectors: List of selectors to optimize
            driver: WebDriver instance for testing
            validation_elements: Elements to validate against
            
        Returns:
            List of optimized selectors with performance metrics
        """
        self.logger.info(f"Optimizing {len(selectors)} selectors")
        
        optimized_selectors = []
        expected_count = len(validation_elements) if validation_elements else None
        
        for selector in selectors:
            test_result = self.test_selector_robustness(selector, driver, expected_count)
            
            if test_result.get('is_reliable', False):
                optimized_selectors.append({
                    "selector": selector,
                    "type": "xpath" if selector.startswith('//') else "css",
                    "robustness_score": test_result.get('robustness_score', 0),
                    "specificity_score": test_result.get('specificity_score', 0),
                    "performance_rating": test_result.get('performance_rating', 'poor'),
                    "found_elements": test_result.get('found_elements', 0)
                })
        
        # Sort by robustness score (descending)
        optimized_selectors.sort(key=lambda x: x['robustness_score'], reverse=True)
        
        self.logger.info(f"Optimized to {len(optimized_selectors)} reliable selectors")
        return optimized_selectors
    
    def _generate_primary_selectors(self, elements: List[WebElement]) -> List[str]:
        """Generate primary CSS selectors based on common attributes"""
        selectors = []
        
        # Analyze common classes
        common_classes = self._find_common_classes(elements)
        for cls in common_classes:
            selectors.append(f".{cls}")
        
        # Analyze common tags with classes
        tag_class_combinations = self._find_tag_class_combinations(elements)
        selectors.extend(tag_class_combinations)
        
        # Analyze common attributes
        attribute_selectors = self._find_attribute_selectors(elements)
        selectors.extend(attribute_selectors)
        
        return list(set(selectors))  # Remove duplicates
    
    def _generate_fallback_selectors(self, elements: List[WebElement]) -> List[str]:
        """Generate fallback selectors for when primary selectors fail"""
        selectors = []
        
        # Tag-based selectors
        common_tags = self._find_common_tags(elements)
        for tag in common_tags:
            selectors.append(tag)
        
        # Partial class matching
        partial_classes = self._find_partial_class_patterns(elements)
        for pattern in partial_classes:
            selectors.append(f"[class*='{pattern}']")
        
        # Position-based selectors
        position_selectors = self._generate_position_selectors(elements)
        selectors.extend(position_selectors)
        
        return selectors
    
    def _generate_attribute_selectors(self, elements: List[WebElement]) -> List[str]:
        """Generate attribute-based selectors"""
        selectors = []
        
        # Common attributes to check
        attributes_to_check = ['id', 'name', 'role', 'type', 'data-*']
        
        for attr in attributes_to_check:
            if attr == 'data-*':
                # Handle data attributes specially
                data_selectors = self._find_data_attribute_selectors(elements)
                selectors.extend(data_selectors)
            else:
                attr_selectors = self._find_specific_attribute_selectors(elements, attr)
                selectors.extend(attr_selectors)
        
        return selectors
    
    def _generate_xpath_selectors(self, elements: List[WebElement]) -> List[str]:
        """Generate XPath selectors"""
        selectors = []
        
        # Text-based XPath
        text_patterns = self._find_text_patterns(elements)
        for pattern in text_patterns:
            selectors.append(f"//*[contains(text(), '{pattern}')]")
        
        # Attribute-based XPath
        for element in elements[:3]:  # Sample first 3 elements
            try:
                tag = element.tag_name.lower()
                class_attr = element.get_attribute('class')
                
                if class_attr:
                    classes = class_attr.split()
                    for cls in classes:
                        xpath = f"//{tag}[contains(@class, '{cls}')]"
                        if xpath not in selectors:
                            selectors.append(xpath)
                
                # ID-based XPath
                element_id = element.get_attribute('id')
                if element_id:
                    selectors.append(f"//{tag}[@id='{element_id}']")
                    
            except Exception:
                continue
        
        return selectors
    
    def _generate_combined_selectors(self, elements: List[WebElement]) -> List[str]:
        """Generate combined selectors using multiple criteria"""
        selectors = []
        
        # Tag + class combinations
        tag_class_combos = self._find_tag_class_combinations(elements)
        selectors.extend(tag_class_combos)
        
        # Parent-child relationships
        parent_child_selectors = self._find_parent_child_selectors(elements)
        selectors.extend(parent_child_selectors)
        
        # Sibling selectors
        sibling_selectors = self._find_sibling_selectors(elements)
        selectors.extend(sibling_selectors)
        
        return selectors
    
    def _create_extraction_plan(self, elements: List[WebElement], 
                              target_attributes: List[str]) -> Dict[str, Any]:
        """Create a plan for extracting data from elements"""
        plan = {
            "target_attributes": target_attributes,
            "extraction_methods": {},
            "data_processing": [],
            "validation_rules": []
        }
        
        for attr in target_attributes:
            if attr == 'text':
                plan["extraction_methods"][attr] = "element.text or element.get_attribute('textContent')"
            elif attr in ['href', 'src', 'alt', 'title']:
                plan["extraction_methods"][attr] = f"element.get_attribute('{attr}')"
            else:
                plan["extraction_methods"][attr] = f"element.get_attribute('{attr}')"
        
        # Add data processing suggestions
        plan["data_processing"] = [
            "Strip whitespace from text content",
            "Validate URLs are absolute",
            "Handle missing attributes gracefully",
            "Convert relative URLs to absolute"
        ]
        
        # Add validation rules
        plan["validation_rules"] = [
            "Check if extracted data is not empty",
            "Validate data format (URLs, numbers, etc.)",
            "Ensure consistent data structure across elements"
        ]
        
        return plan
    
    def _find_common_classes(self, elements: List[WebElement]) -> List[str]:
        """Find CSS classes common to multiple elements"""
        class_counter = Counter()
        
        for element in elements:
            try:
                class_attr = element.get_attribute('class')
                if class_attr:
                    classes = class_attr.split()
                    class_counter.update(classes)
            except Exception:
                continue
        
        # Return classes that appear in at least 30% of elements
        min_frequency = max(1, len(elements) * 0.3)
        return [cls for cls, count in class_counter.items() if count >= min_frequency]
    
    def _find_tag_class_combinations(self, elements: List[WebElement]) -> List[str]:
        """Find tag + class combinations"""
        combinations = []
        
        for element in elements:
            try:
                tag = element.tag_name.lower()
                class_attr = element.get_attribute('class')
                
                if class_attr:
                    classes = class_attr.split()
                    for cls in classes:
                        combo = f"{tag}.{cls}"
                        if combo not in combinations:
                            combinations.append(combo)
            except Exception:
                continue
        
        return combinations[:10]  # Limit results
    
    def _find_attribute_selectors(self, elements: List[WebElement]) -> List[str]:
        """Find attribute-based selectors"""
        selectors = []
        
        for element in elements[:5]:  # Sample first 5 elements
            try:
                # Check common attributes
                for attr in ['id', 'name', 'role', 'type']:
                    value = element.get_attribute(attr)
                    if value:
                        selectors.append(f"[{attr}='{value}']")
                        
                        # Partial matching for IDs and names
                        if attr in ['id', 'name'] and len(value) > 5:
                            # Extract pattern (remove numbers)
                            pattern = re.sub(r'\d+', '', value)
                            if pattern and len(pattern) > 2:
                                selectors.append(f"[{attr}*='{pattern}']")
            except Exception:
                continue
        
        return list(set(selectors))
    
    def _find_common_tags(self, elements: List[WebElement]) -> List[str]:
        """Find common tag names"""
        tag_counter = Counter()
        
        for element in elements:
            try:
                tag_counter[element.tag_name.lower()] += 1
            except Exception:
                continue
        
        return [tag for tag, count in tag_counter.most_common(5)]
    
    def _find_partial_class_patterns(self, elements: List[WebElement]) -> List[str]:
        """Find partial class name patterns"""
        patterns = set()
        
        for element in elements:
            try:
                class_attr = element.get_attribute('class')
                if class_attr:
                    classes = class_attr.split()
                    for cls in classes:
                        # Extract meaningful patterns
                        if len(cls) > 4:
                            # Remove numbers and get base pattern
                            pattern = re.sub(r'\d+', '', cls)
                            if len(pattern) > 2:
                                patterns.add(pattern)
            except Exception:
                continue
        
        return list(patterns)[:10]
    
    def _generate_position_selectors(self, elements: List[WebElement]) -> List[str]:
        """Generate position-based selectors"""
        selectors = []
        
        # nth-child selectors (sample approach)
        if len(elements) > 1:
            selectors.extend([
                ":nth-child(odd)",
                ":nth-child(even)",
                ":first-child",
                ":last-child"
            ])
        
        return selectors
    
    def _find_data_attribute_selectors(self, elements: List[WebElement]) -> List[str]:
        """Find data attribute selectors"""
        selectors = []
        
        for element in elements[:3]:  # Sample first 3
            try:
                # Get all attributes (this is a simplified approach)
                # In practice, you might need to use JavaScript to get all attributes
                attrs = element.get_property('attributes') or []
                for attr in attrs:
                    attr_name = attr.get('name', '')
                    if attr_name.startswith('data-'):
                        attr_value = attr.get('value', '')
                        if attr_value:
                            selectors.append(f"[{attr_name}='{attr_value}']")
            except Exception:
                continue
        
        return selectors
    
    def _find_specific_attribute_selectors(self, elements: List[WebElement], 
                                         attribute: str) -> List[str]:
        """Find selectors for a specific attribute"""
        selectors = []
        value_counter = Counter()
        
        for element in elements:
            try:
                value = element.get_attribute(attribute)
                if value:
                    value_counter[value] += 1
            except Exception:
                continue
        
        # Create selectors for common values
        for value, count in value_counter.items():
            if count > 1:  # Appears in multiple elements
                selectors.append(f"[{attribute}='{value}']")
        
        return selectors
    
    def _find_text_patterns(self, elements: List[WebElement]) -> List[str]:
        """Find common text patterns"""
        patterns = set()
        
        for element in elements:
            try:
                text = element.text.strip()
                if text and len(text) > 2:
                    # Extract words that might be patterns
                    words = re.findall(r'\b\w{3,}\b', text)
                    for word in words[:2]:  # Limit to first 2 words
                        patterns.add(word)
            except Exception:
                continue
        
        return list(patterns)[:10]
    
    def _find_parent_child_selectors(self, elements: List[WebElement]) -> List[str]:
        """Find parent-child relationship selectors"""
        selectors = []
        
        for element in elements[:3]:  # Sample first 3
            try:
                parent = element.find_element(By.XPATH, "..")
                parent_tag = parent.tag_name.lower()
                child_tag = element.tag_name.lower()
                
                parent_class = parent.get_attribute('class')
                if parent_class:
                    parent_classes = parent_class.split()
                    for cls in parent_classes[:2]:  # First 2 classes
                        selector = f".{cls} > {child_tag}"
                        if selector not in selectors:
                            selectors.append(selector)
                
                # Simple parent > child
                simple_selector = f"{parent_tag} > {child_tag}"
                if simple_selector not in selectors:
                    selectors.append(simple_selector)
                    
            except Exception:
                continue
        
        return selectors
    
    def _find_sibling_selectors(self, elements: List[WebElement]) -> List[str]:
        """Find sibling relationship selectors"""
        selectors = []
        
        # This is a simplified implementation
        # In practice, you'd analyze actual sibling relationships
        common_tags = self._find_common_tags(elements)
        
        for tag in common_tags[:2]:
            selectors.extend([
                f"{tag} + {tag}",  # Adjacent sibling
                f"{tag} ~ {tag}"   # General sibling
            ])
        
        return selectors
    
    def _calculate_robustness_score(self, selector: str, found_count: int, 
                                  expected_count: Optional[int]) -> float:
        """Calculate robustness score for a selector"""
        if expected_count is None:
            # If no expected count, base score on selector characteristics
            base_score = 0.5
            
            # Bonus for finding elements
            if found_count > 0:
                base_score += 0.3
            
            # Penalty for overly specific selectors
            specificity = self._calculate_specificity_score(selector)
            if specificity > 50:
                base_score -= 0.2
            
            return max(0, min(1, base_score))
        
        if expected_count == 0:
            return 1.0 if found_count == 0 else 0.0
        
        # Calculate match ratio
        match_ratio = min(found_count / expected_count, 1.0)
        
        # Penalty for finding too many elements (over-matching)
        if found_count > expected_count * 1.5:
            match_ratio *= 0.7
        
        return match_ratio
    
    def _calculate_specificity_score(self, selector: str) -> int:
        """Calculate CSS selector specificity score"""
        specificity = 0
        
        # IDs (highest specificity)
        specificity += selector.count('#') * 100
        
        # Classes, attributes, pseudo-classes
        specificity += selector.count('.') * 10
        specificity += selector.count('[') * 10
        specificity += selector.count(':') * 10
        
        # Elements and pseudo-elements
        tag_pattern = r'\b(?:div|span|a|p|h[1-6]|ul|li|ol|table|tr|td|th|form|input|button|img|nav|header|footer|section|article)\b'
        specificity += len(re.findall(tag_pattern, selector, re.IGNORECASE))
        
        return specificity
    
    def _rate_performance(self, robustness_score: float, specificity_score: int) -> str:
        """Rate selector performance"""
        if robustness_score >= 0.9 and specificity_score <= 30:
            return "excellent"
        elif robustness_score >= 0.8 and specificity_score <= 50:
            return "good"
        elif robustness_score >= 0.6:
            return "fair"
        else:
            return "poor"