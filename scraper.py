import os
import time
import logging
from typing import Optional, Dict, List, Any, Union
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium_stealth import stealth
from webdriver_manager.chrome import ChromeDriverManager
from utils.logger import setup_logger, log_function_call
from utils.interactions import ElementInteractor
from utils.element_mapper import ElementMapper

class StealthScraper:
    """A stealth web scraper using selenium-stealth with advanced element mapping"""
    
    def __init__(self, 
                 headless: bool = False,
                 window_size: tuple = (1920, 1080),
                 user_agent: Optional[str] = None,
                 proxy: Optional[str] = None,
                 download_dir: Optional[str] = None,
                 page_load_timeout: int = 30,
                 implicit_wait: int = 10):
        """Initialize the StealthScraper
        
        Args:
            headless: Whether to run browser in headless mode
            window_size: Browser window size (width, height)
            user_agent: Custom user agent string
            proxy: Proxy server (format: host:port)
            download_dir: Directory for downloads
            page_load_timeout: Page load timeout in seconds
            implicit_wait: Implicit wait timeout in seconds
        """
        self.headless = headless
        self.window_size = window_size
        self.user_agent = user_agent or self._get_default_user_agent()
        self.proxy = proxy
        self.download_dir = download_dir or os.path.join(os.getcwd(), 'downloads')
        self.page_load_timeout = page_load_timeout
        self.implicit_wait = implicit_wait
        
        # Initialize components
        self.driver: Optional[webdriver.Chrome] = None
        self.interactor: Optional[ElementInteractor] = None
        self.mapper: Optional[ElementMapper] = None
        self.logger = setup_logger('stealth_scraper')
        
        # Create download directory if it doesn't exist
        os.makedirs(self.download_dir, exist_ok=True)
        
        self.logger.info(f"StealthScraper initialized with headless={headless}, window_size={window_size}")
    
    def _get_default_user_agent(self) -> str:
        """Get a realistic default user agent"""
        return ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
    
    @log_function_call
    def _setup_chrome_options(self) -> Options:
        """Set up Chrome options for stealth browsing
        
        Returns:
            Configured Chrome options
        """
        options = Options()
        
        # Basic stealth options
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option('excludeSwitches', ['enable-automation'])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Window size and display
        if self.headless:
            options.add_argument('--headless=new')
            self.logger.debug("Running in headless mode")
        else:
            options.add_argument('--start-maximized')
        
        options.add_argument(f'--window-size={self.window_size[0]},{self.window_size[1]}')
        
        # User agent
        options.add_argument(f'--user-agent={self.user_agent}')
        
        # Proxy configuration
        if self.proxy:
            options.add_argument(f'--proxy-server={self.proxy}')
            self.logger.debug(f"Using proxy: {self.proxy}")
        
        # Download preferences
        prefs = {
            'download.default_directory': self.download_dir,
            'download.prompt_for_download': False,
            'download.directory_upgrade': True,
            'safebrowsing.enabled': True,
            'profile.default_content_setting_values.notifications': 2,
            'profile.default_content_settings.popups': 0
        }
        options.add_experimental_option('prefs', prefs)
        
        # Additional stealth options
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-plugins-discovery')
        options.add_argument('--disable-web-security')
        options.add_argument('--disable-features=VizDisplayCompositor')
        options.add_argument('--disable-ipc-flooding-protection')
        
        self.logger.debug("Chrome options configured for stealth browsing")
        return options
    
    @log_function_call
    def start_browser(self) -> bool:
        """Start the Chrome browser with stealth configuration
        
        Returns:
            True if browser started successfully, False otherwise
        """
        try:
            self.logger.info("Starting Chrome browser with stealth configuration")
            
            # Set up Chrome options
            options = self._setup_chrome_options()
            
            # Set up Chrome service with automatic driver management
            service = Service(ChromeDriverManager().install())
            
            # Create the driver
            self.driver = webdriver.Chrome(service=service, options=options)
            
            # Configure timeouts
            self.driver.set_page_load_timeout(self.page_load_timeout)
            self.driver.implicitly_wait(self.implicit_wait)
            
            # Apply stealth configuration
            stealth(self.driver,
                   languages=["en-US", "en"],
                   vendor="Google Inc.",
                   platform="Win32",
                   webgl_vendor="Intel Inc.",
                   renderer="Intel Iris OpenGL Engine",
                   fix_hairline=True,
                   run_on_insecure_origins=False)
            
            # Initialize utility classes
            self.interactor = ElementInteractor(self.driver, self.implicit_wait)
            self.mapper = ElementMapper(self.driver)
            
            # Execute additional stealth JavaScript
            self._execute_stealth_scripts()
            
            self.logger.info("Browser started successfully with stealth configuration")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to start browser: {str(e)}")
            return False
    
    @log_function_call
    def _execute_stealth_scripts(self):
        """Execute additional JavaScript for stealth browsing"""
        stealth_scripts = [
            # Remove webdriver property
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})",
            
            # Mock chrome runtime
            "window.chrome = {runtime: {}}",
            
            # Mock permissions
            "Object.defineProperty(navigator, 'permissions', {get: () => ({query: () => Promise.resolve({state: 'granted'})})})",
            
            # Mock plugins
            "Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})",
            
            # Mock languages
            "Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})",
        ]
        
        for script in stealth_scripts:
            try:
                self.driver.execute_script(script)
            except Exception as e:
                self.logger.debug(f"Failed to execute stealth script: {str(e)}")
    
    @log_function_call
    def navigate_to(self, url: str, wait_for_load: bool = True) -> bool:
        """Navigate to a URL
        
        Args:
            url: URL to navigate to
            wait_for_load: Whether to wait for page to fully load
            
        Returns:
            True if navigation successful, False otherwise
        """
        if not self.driver:
            self.logger.error("Browser not started. Call start_browser() first.")
            return False
        
        try:
            self.logger.info(f"Navigating to: {url}")
            self.driver.get(url)
            
            if wait_for_load and self.interactor:
                self.interactor.wait_for_page_load()
            
            # Clear element mapping cache for new page
            if self.mapper:
                self.mapper.clear_cache()
            
            self.logger.info(f"Successfully navigated to: {url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to navigate to {url}: {str(e)}")
            return False
    
    @log_function_call
    def get_page_elements(self, refresh: bool = False) -> Dict[str, WebElement]:
        """Get mapping of visible text to web elements
        
        Args:
            refresh: Whether to refresh the element mapping
            
        Returns:
            Dictionary mapping text to WebElements
        """
        if not self.mapper:
            self.logger.error("Element mapper not initialized")
            return {}
        
        return self.mapper.map_page_elements(refresh_cache=refresh)
    
    @log_function_call
    def find_element_by_text(self, text: str, partial_match: bool = True) -> Optional[WebElement]:
        """Find an element by its visible text
        
        Args:
            text: Text to search for
            partial_match: Whether to allow partial matches
            
        Returns:
            WebElement if found, None otherwise
        """
        if not self.mapper:
            self.logger.error("Element mapper not initialized")
            return None
        
        return self.mapper.find_element_by_text(text, partial_match)
    
    @log_function_call
    def click_element_by_text(self, text: str, partial_match: bool = True) -> bool:
        """Click an element by its visible text
        
        Args:
            text: Text of element to click
            partial_match: Whether to allow partial matches
            
        Returns:
            True if click successful, False otherwise
        """
        element = self.find_element_by_text(text, partial_match)
        if not element:
            self.logger.error(f"Element with text '{text}' not found")
            return False
        
        if not self.interactor:
            self.logger.error("Element interactor not initialized")
            return False
        
        return self.interactor.safe_click(element)
    
    @log_function_call
    def type_in_element_by_text(self, text: str, input_text: str, 
                               partial_match: bool = True, clear_first: bool = True) -> bool:
        """Type text into an input element found by its visible text
        
        Args:
            text: Text to identify the input element
            input_text: Text to type into the element
            partial_match: Whether to allow partial matches
            clear_first: Whether to clear the field first
            
        Returns:
            True if typing successful, False otherwise
        """
        element = self.find_element_by_text(text, partial_match)
        if not element:
            self.logger.error(f"Input element with text '{text}' not found")
            return False
        
        if not self.interactor:
            self.logger.error("Element interactor not initialized")
            return False
        
        return self.interactor.safe_send_keys(element, input_text, clear_first)
    
    @log_function_call
    def get_element_text(self, text_identifier: str, partial_match: bool = True) -> Optional[str]:
        """Get text content from an element
        
        Args:
            text_identifier: Text to identify the element
            partial_match: Whether to allow partial matches
            
        Returns:
            Element text content or None if not found
        """
        element = self.find_element_by_text(text_identifier, partial_match)
        if not element:
            return None
        
        if not self.interactor:
            self.logger.error("Element interactor not initialized")
            return None
        
        return self.interactor.get_element_text(element)
    
    @log_function_call
    def search_elements_by_pattern(self, pattern: str, use_regex: bool = False) -> List[tuple]:
        """Search for elements matching a text pattern
        
        Args:
            pattern: Search pattern
            use_regex: Whether to treat pattern as regex
            
        Returns:
            List of (text, element) tuples
        """
        if not self.mapper:
            self.logger.error("Element mapper not initialized")
            return []
        
        return self.mapper.search_elements_by_pattern(pattern, use_regex)
    
    @log_function_call
    def take_screenshot(self, filename: Optional[str] = None) -> str:
        """Take a screenshot of the current page
        
        Args:
            filename: Custom filename for screenshot
            
        Returns:
            Path to saved screenshot
        """
        if not self.driver:
            self.logger.error("Browser not started")
            return ""
        
        if not filename:
            timestamp = time.strftime('%Y%m%d_%H%M%S')
            filename = f"screenshot_{timestamp}.png"
        
        screenshot_path = os.path.join(self.download_dir, filename)
        
        try:
            self.driver.save_screenshot(screenshot_path)
            self.logger.info(f"Screenshot saved: {screenshot_path}")
            return screenshot_path
        except Exception as e:
            self.logger.error(f"Failed to take screenshot: {str(e)}")
            return ""
    
    @log_function_call
    def get_page_source(self) -> str:
        """Get the current page source
        
        Returns:
            Page source HTML
        """
        if not self.driver:
            self.logger.error("Browser not started")
            return ""
        
        try:
            return self.driver.page_source
        except Exception as e:
            self.logger.error(f"Failed to get page source: {str(e)}")
            return ""
    
    @log_function_call
    def execute_script(self, script: str, *args) -> Any:
        """Execute JavaScript on the current page
        
        Args:
            script: JavaScript code to execute
            *args: Arguments to pass to the script
            
        Returns:
            Script execution result
        """
        if not self.driver:
            self.logger.error("Browser not started")
            return None
        
        try:
            result = self.driver.execute_script(script, *args)
            self.logger.debug(f"JavaScript executed successfully")
            return result
        except Exception as e:
            self.logger.error(f"Failed to execute JavaScript: {str(e)}")
            return None
    
    @log_function_call
    def wait_for_element(self, locator: tuple, timeout: Optional[int] = None) -> Optional[WebElement]:
        """Wait for an element to be present
        
        Args:
            locator: Tuple of (By, value)
            timeout: Custom timeout
            
        Returns:
            WebElement if found, None otherwise
        """
        if not self.interactor:
            self.logger.error("Element interactor not initialized")
            return None
        
        try:
            return self.interactor.wait_for_element(locator, timeout)
        except Exception as e:
            self.logger.error(f"Element not found: {str(e)}")
            return None
    
    @log_function_call
    def close_browser(self):
        """Close the browser and clean up resources"""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info("Browser closed successfully")
            except Exception as e:
                self.logger.error(f"Error closing browser: {str(e)}")
            finally:
                self.driver = None
                self.interactor = None
                self.mapper = None
    
    def __enter__(self):
        """Context manager entry"""
        self.start_browser()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close_browser()
    
    def __del__(self):
        """Destructor to ensure browser is closed"""
        if hasattr(self, 'driver') and self.driver:
            self.close_browser()