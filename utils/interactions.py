import time
import logging
from typing import Optional, List, Union
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait, Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import (
    TimeoutException, ElementNotInteractableException, 
    StaleElementReferenceException, NoSuchElementException
)
from .logger import log_function_call, setup_logger

class ElementInteractor:
    """Utility class for interacting with web elements using selenium-stealth"""
    
    def __init__(self, driver: WebDriver, default_timeout: int = 10):
        """Initialize the ElementInteractor
        
        Args:
            driver: Selenium WebDriver instance
            default_timeout: Default timeout for element operations
        """
        self.driver = driver
        self.default_timeout = default_timeout
        self.logger = setup_logger('element_interactor')
        self.action_chains = ActionChains(driver)
        
        self.logger.info(f"ElementInteractor initialized with timeout: {default_timeout}s")
    
    @log_function_call
    def wait_for_element(self, locator: tuple, timeout: Optional[int] = None) -> WebElement:
        """Wait for an element to be present and return it
        
        Args:
            locator: Tuple of (By, value) for element location
            timeout: Custom timeout (uses default if None)
            
        Returns:
            WebElement when found
            
        Raises:
            TimeoutException: If element not found within timeout
        """
        timeout = timeout or self.default_timeout
        self.logger.debug(f"Waiting for element {locator} with timeout {timeout}s")
        
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(locator)
            )
            self.logger.debug(f"Element {locator} found successfully")
            return element
        except TimeoutException:
            self.logger.error(f"Element {locator} not found within {timeout}s")
            raise
    
    @log_function_call
    def wait_for_clickable(self, locator: tuple, timeout: Optional[int] = None) -> WebElement:
        """Wait for an element to be clickable and return it
        
        Args:
            locator: Tuple of (By, value) for element location
            timeout: Custom timeout (uses default if None)
            
        Returns:
            WebElement when clickable
        """
        timeout = timeout or self.default_timeout
        self.logger.debug(f"Waiting for clickable element {locator}")
        
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(locator)
            )
            self.logger.debug(f"Element {locator} is clickable")
            return element
        except TimeoutException:
            self.logger.error(f"Element {locator} not clickable within {timeout}s")
            raise
    
    @log_function_call
    def safe_click(self, element: Union[WebElement, tuple], timeout: Optional[int] = None, 
                   retry_count: int = 3) -> bool:
        """Safely click an element with retries
        
        Args:
            element: WebElement or locator tuple
            timeout: Custom timeout
            retry_count: Number of retry attempts
            
        Returns:
            True if click successful, False otherwise
        """
        if isinstance(element, tuple):
            element = self.wait_for_clickable(element, timeout)
        
        for attempt in range(retry_count):
            try:
                self.logger.debug(f"Attempting to click element (attempt {attempt + 1}/{retry_count})")
                
                # Scroll element into view
                self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
                time.sleep(0.5)
                
                # Try regular click first
                element.click()
                self.logger.debug("Element clicked successfully")
                return True
                
            except (ElementNotInteractableException, StaleElementReferenceException) as e:
                self.logger.warning(f"Click attempt {attempt + 1} failed: {str(e)}")
                
                if attempt < retry_count - 1:
                    # Try JavaScript click as fallback
                    try:
                        self.logger.debug("Trying JavaScript click as fallback")
                        self.driver.execute_script("arguments[0].click();", element)
                        self.logger.debug("JavaScript click successful")
                        return True
                    except Exception as js_error:
                        self.logger.warning(f"JavaScript click failed: {str(js_error)}")
                        time.sleep(1)
                else:
                    self.logger.error(f"All click attempts failed for element")
                    return False
        
        return False
    
    @log_function_call
    def safe_send_keys(self, element: Union[WebElement, tuple], text: str, 
                       clear_first: bool = True, timeout: Optional[int] = None) -> bool:
        """Safely send keys to an element
        
        Args:
            element: WebElement or locator tuple
            text: Text to send
            clear_first: Whether to clear the field first
            timeout: Custom timeout
            
        Returns:
            True if successful, False otherwise
        """
        if isinstance(element, tuple):
            element = self.wait_for_element(element, timeout)
        
        try:
            self.logger.debug(f"Sending keys '{text}' to element")
            
            # Scroll into view and focus
            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
            element.click()
            
            if clear_first:
                element.clear()
                self.logger.debug("Element cleared")
            
            element.send_keys(text)
            self.logger.debug(f"Keys sent successfully: '{text}'")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to send keys '{text}': {str(e)}")
            return False
    
    @log_function_call
    def select_dropdown_option(self, element: Union[WebElement, tuple], 
                              option_text: Optional[str] = None, 
                              option_value: Optional[str] = None,
                              option_index: Optional[int] = None) -> bool:
        """Select an option from a dropdown
        
        Args:
            element: Select element or locator tuple
            option_text: Text of option to select
            option_value: Value of option to select
            option_index: Index of option to select
            
        Returns:
            True if successful, False otherwise
        """
        if isinstance(element, tuple):
            element = self.wait_for_element(element)
        
        try:
            select = Select(element)
            
            if option_text:
                self.logger.debug(f"Selecting option by text: '{option_text}'")
                select.select_by_visible_text(option_text)
            elif option_value:
                self.logger.debug(f"Selecting option by value: '{option_value}'")
                select.select_by_value(option_value)
            elif option_index is not None:
                self.logger.debug(f"Selecting option by index: {option_index}")
                select.select_by_index(option_index)
            else:
                self.logger.error("No selection criteria provided")
                return False
            
            self.logger.debug("Dropdown option selected successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to select dropdown option: {str(e)}")
            return False
    
    @log_function_call
    def hover_over_element(self, element: Union[WebElement, tuple]) -> bool:
        """Hover over an element
        
        Args:
            element: WebElement or locator tuple
            
        Returns:
            True if successful, False otherwise
        """
        if isinstance(element, tuple):
            element = self.wait_for_element(element)
        
        try:
            self.logger.debug("Hovering over element")
            self.action_chains.move_to_element(element).perform()
            self.logger.debug("Hover action completed")
            return True
        except Exception as e:
            self.logger.error(f"Failed to hover over element: {str(e)}")
            return False
    
    @log_function_call
    def scroll_to_element(self, element: Union[WebElement, tuple]) -> bool:
        """Scroll to bring an element into view
        
        Args:
            element: WebElement or locator tuple
            
        Returns:
            True if successful, False otherwise
        """
        if isinstance(element, tuple):
            element = self.wait_for_element(element)
        
        try:
            self.logger.debug("Scrolling to element")
            self.driver.execute_script("arguments[0].scrollIntoView({behavior: 'smooth', block: 'center'});", element)
            time.sleep(1)  # Wait for smooth scroll to complete
            self.logger.debug("Scrolled to element successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to scroll to element: {str(e)}")
            return False
    
    @log_function_call
    def wait_for_page_load(self, timeout: Optional[int] = None) -> bool:
        """Wait for page to fully load
        
        Args:
            timeout: Custom timeout
            
        Returns:
            True if page loaded, False if timeout
        """
        timeout = timeout or self.default_timeout
        self.logger.debug(f"Waiting for page load with timeout {timeout}s")
        
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda driver: driver.execute_script("return document.readyState") == "complete"
            )
            self.logger.debug("Page loaded successfully")
            return True
        except TimeoutException:
            self.logger.error(f"Page did not load within {timeout}s")
            return False
    
    @log_function_call
    def get_element_text(self, element: Union[WebElement, tuple]) -> Optional[str]:
        """Get text content from an element
        
        Args:
            element: WebElement or locator tuple
            
        Returns:
            Element text or None if failed
        """
        if isinstance(element, tuple):
            element = self.wait_for_element(element)
        
        try:
            text = element.text.strip()
            self.logger.debug(f"Retrieved element text: '{text}'")
            return text
        except Exception as e:
            self.logger.error(f"Failed to get element text: {str(e)}")
            return None
    
    @log_function_call
    def is_element_visible(self, element: Union[WebElement, tuple]) -> bool:
        """Check if an element is visible on the page
        
        Args:
            element: WebElement or locator tuple
            
        Returns:
            True if visible, False otherwise
        """
        try:
            if isinstance(element, tuple):
                element = self.driver.find_element(*element)
            
            is_displayed = element.is_displayed()
            is_enabled = element.is_enabled()
            
            # Check if element has non-zero dimensions
            size = element.size
            has_size = size['width'] > 0 and size['height'] > 0
            
            visible = is_displayed and is_enabled and has_size
            self.logger.debug(f"Element visibility: displayed={is_displayed}, enabled={is_enabled}, has_size={has_size}, visible={visible}")
            
            return visible
            
        except (NoSuchElementException, StaleElementReferenceException) as e:
            self.logger.debug(f"Element not found or stale: {str(e)}")
            return False
        except Exception as e:
            self.logger.error(f"Error checking element visibility: {str(e)}")
            return False