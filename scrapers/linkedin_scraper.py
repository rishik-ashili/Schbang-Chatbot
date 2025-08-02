import json
import time
import re
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import logging
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service
import platform

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LinkedInScraper:
    def __init__(self, headless: bool = True, wait_time: int = 10):
        self.wait_time = wait_time
        self.setup_driver(headless)
        
    def setup_driver(self, headless: bool):
        """Setup Chrome driver with optimal settings"""
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        try:
            service = Service(ChromeDriverManager(version="latest").install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
        except Exception as e:
            logger.warning(f"Method 1 failed: {e}")
            try:
                self.driver = webdriver.Chrome(options=chrome_options)
            except Exception as e2:
                logger.warning(f"Method 2 failed: {e2}")
                try:
                    import shutil
                    import os
                    cache_path = os.path.expanduser("~/.wdm")
                    if os.path.exists(cache_path):
                        shutil.rmtree(cache_path)
                    
                    driver_path = ChromeDriverManager().install()
                    service = Service(driver_path)
                    self.driver = webdriver.Chrome(service=service, options=chrome_options)
                except Exception as e3:
                    logger.error(f"All methods failed. Error: {e3}")
                    raise Exception("Could not initialize Chrome WebDriver. Please install ChromeDriver manually.")
        
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.wait = WebDriverWait(self.driver, self.wait_time)
    
    def login(self, email: str, password: str) -> bool:
        """Login to LinkedIn (required for accessing profiles)"""
        try:
            self.driver.get("https://www.linkedin.com/login")
            
            email_field = self.wait.until(EC.presence_of_element_located((By.ID, "username")))
            password_field = self.driver.find_element(By.ID, "password")
            
            email_field.send_keys(email)
            password_field.send_keys(password)
            
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            time.sleep(5)
            
            if "feed" in self.driver.current_url or "in/" in self.driver.current_url:
                logger.info("Successfully logged in to LinkedIn")
                return True
            else:
                logger.error("Login failed")
                return False
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False
    
    def extract_profile_username(self, profile_url: str) -> Optional[str]:
        """Extract username from LinkedIn profile URL"""
        patterns = [
            r'linkedin\.com/in/([^/?]+)',
            r'linkedin\.com/pub/([^/?]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, profile_url)
            if match:
                return match.group(1)
        return None
    
    def scroll_and_load_posts(self, max_scrolls: int = 10):
        """Scroll down to load more posts"""
        for i in range(max_scrolls):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            try:
                show_more = self.driver.find_element(By.XPATH, "//button[contains(@class, 'scaffold-finite-scroll__load-button')]")
                if show_more.is_displayed():
                    show_more.click()
                    time.sleep(3)
            except NoSuchElementException:
                pass
    
    def extract_post_metrics(self, post_element) -> Dict:
        """Extract engagement metrics from a post"""
        metrics = {
            'likes': 0,
            'comments': 0,
            'shares': 0,
            'total_engagement': 0
        }
        
        try:
            reactions = post_element.find_elements(By.XPATH, ".//span[contains(@class, 'social-counts-reactions')]")
            for reaction in reactions:
                text = reaction.text.strip()
                if text and text.replace(',', '').isdigit():
                    metrics['likes'] = int(text.replace(',', ''))
            
            comments = post_element.find_elements(By.XPATH, ".//button[contains(@aria-label, 'comment')]")
            for comment in comments:
                text = comment.text.strip()
                if 'comment' in text.lower():
                    numbers = re.findall(r'\d+', text.replace(',', ''))
                    if numbers:
                        metrics['comments'] = int(numbers[0])
            
            shares = post_element.find_elements(By.XPATH, ".//button[contains(@aria-label, 'share') or contains(@aria-label, 'repost')]")
            for share in shares:
                text = share.text.strip()
                numbers = re.findall(r'\d+', text.replace(',', ''))
                if numbers:
                    metrics['shares'] = int(numbers[0])
            
            metrics['total_engagement'] = metrics['likes'] + metrics['comments'] + metrics['shares']
            
        except Exception as e:
            logger.error(f"Error extracting metrics: {e}")
        
        return metrics
    
    def extract_post_content(self, post_element) -> Dict:
        """Extract content from a single post"""
        content = {
            'text': '',
            'post_type': 'text',
            'timestamp': '',
            'metrics': {}
        }
        
        try:
            text_elements = post_element.find_elements(By.XPATH, ".//div[contains(@class, 'feed-shared-text')]//span[@dir='ltr']")
            if text_elements:
                content['text'] = ' '.join([elem.text.strip() for elem in text_elements if elem.text.strip()])

            if not content['text']:
                alt_text = post_element.find_elements(By.XPATH, ".//div[contains(@class, 'feed-shared-update-v2__description')]")
                if alt_text:
                    content['text'] = alt_text[0].text.strip()
            
            time_elements = post_element.find_elements(By.XPATH, ".//time")
            if time_elements:
                content['timestamp'] = time_elements[0].get_attribute('datetime') or time_elements[0].text.strip()
            
            if post_element.find_elements(By.XPATH, ".//img[contains(@class, 'feed-shared-image')]"):
                content['post_type'] = 'image'
            elif post_element.find_elements(By.XPATH, ".//video"):
                content['post_type'] = 'video'
            elif post_element.find_elements(By.XPATH, ".//article"):
                content['post_type'] = 'article'
            
            content['metrics'] = self.extract_post_metrics(post_element)
            
        except Exception as e:
            logger.error(f"Error extracting post content: {e}")
        
        return content
    
    def scrape_profile_posts(self, profile_url: str, max_posts: int = 50) -> List[Dict]:
        """Scrape posts from a LinkedIn profile"""
        try:
            username = self.extract_profile_username(profile_url)
            if not username:
                logger.error(f"Could not extract username from {profile_url}")
                return []
            
            activity_url = f"https://www.linkedin.com/in/{username}/recent-activity/all/"
            logger.info(f"Navigating to: {activity_url}")
            
            self.driver.get(activity_url)
            time.sleep(5)
            
            self.scroll_and_load_posts(max_scrolls=15)
            
            posts = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'feed-shared-update-v2')]")
            logger.info(f"Found {len(posts)} posts")
            
            extracted_posts = []
            
            for i, post in enumerate(posts[:max_posts]):
                try:
                    post_data = self.extract_post_content(post)
                    
                    if post_data['text'] and len(post_data['text']) > 50:
                        post_data['post_index'] = i + 1
                        post_data['profile_url'] = profile_url
                        extracted_posts.append(post_data)
                        
                        logger.info(f"Extracted post {len(extracted_posts)}: {post_data['text'][:100]}...")
                    
                except Exception as e:
                    logger.error(f"Error processing post {i}: {e}")
                    continue
            
            extracted_posts.sort(key=lambda x: x['metrics']['total_engagement'], reverse=True)
            
            return extracted_posts[:max_posts]
            
        except Exception as e:
            logger.error(f"Error scraping profile posts: {e}")
            return []
    
    def save_results(self, posts: List[Dict], filename: str = 'linkedin_posts.json'):
        """Save scraped posts to JSON file"""
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump({
                'scraped_at': datetime.now().isoformat(),
                'total_posts': len(posts),
                'posts': posts
            }, f, indent=2, ensure_ascii=False)
        
        logger.info(f"Saved {len(posts)} posts to {filename}")
    
    def close(self):
        """Close the browser"""
        if hasattr(self, 'driver'):
            self.driver.quit()

# Usage example
if __name__ == "__main__":
    LINKEDIN_EMAIL = "your_email@example.com"  # Replace with your LinkedIn email
    LINKEDIN_PASSWORD = "your_password"         # Replace with your LinkedIn password
    PROFILE_URL = "https://www.linkedin.com/in/harshilk/"  # Target profile
    
    scraper = LinkedInScraper(headless=False)  # Set to True for headless mode
    
    try:
        if scraper.login(LINKEDIN_EMAIL, LINKEDIN_PASSWORD):
            posts = scraper.scrape_profile_posts(PROFILE_URL, max_posts=50)
            
            scraper.save_results(posts)
            
            print(f"Successfully scraped {len(posts)} posts")
            for i, post in enumerate(posts[:5]):  # Show top 5
                print(f"\nPost {i+1}:")
                print(f"Engagement: {post['metrics']['total_engagement']}")
                print(f"Text: {post['text'][:200]}...")
        
    except Exception as e:
        logger.error(f"Scraping failed: {e}")
    
    finally:
        scraper.close()