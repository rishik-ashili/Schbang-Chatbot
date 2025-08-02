import json
import time
import re
from typing import List, Dict, Optional
from datetime import datetime
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.common.keys import Keys
import logging
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.service import Service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InstagramScraper:
    def __init__(self, headless: bool = True, wait_time: int = 10):
        self.wait_time = wait_time
        self.setup_driver(headless)
        self.base_url = "https://www.instagram.com"
        
    def setup_driver(self, headless: bool):
        """Setup Chrome driver with Instagram-optimized settings"""
        chrome_options = Options()
        if headless:
            chrome_options.add_argument("--headless")
        
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        chrome_options.add_argument("--window-size=1920,1080")
        
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        self.wait = WebDriverWait(self.driver, self.wait_time)
    
    def login(self, username: str, password: str) -> bool:
        """Login to Instagram"""
        try:
            self.driver.get(f"{self.base_url}/accounts/login/")
            time.sleep(3)
            
            try:
                accept_cookies = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Accept')]")
                accept_cookies.click()
                time.sleep(2)
            except NoSuchElementException:
                pass
            
            username_field = self.wait.until(EC.presence_of_element_located((By.NAME, "username")))
            password_field = self.driver.find_element(By.NAME, "password")
            
            username_field.send_keys(username)
            password_field.send_keys(password)
            
            login_button = self.driver.find_element(By.XPATH, "//button[@type='submit']")
            login_button.click()
            
            time.sleep(5)
            
            try:
                not_now = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Not Now')]")
                not_now.click()
                time.sleep(2)
            except NoSuchElementException:
                pass
            
            try:
                not_now = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Not Now')]")
                not_now.click()
                time.sleep(2)
            except NoSuchElementException:
                pass
            
            if "instagram.com" in self.driver.current_url and "login" not in self.driver.current_url:
                logger.info("Successfully logged in to Instagram")
                return True
            else:
                logger.error("Login failed")
                return False
                
        except Exception as e:
            logger.error(f"Login error: {e}")
            return False
    
    def extract_username_from_url(self, profile_url: str) -> Optional[str]:
        """Extract username from Instagram profile URL"""
        patterns = [
            r'instagram\.com/([^/?]+)',
            r'instagram\.com/([^/]+)/?$'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, profile_url)
            if match:
                username = match.group(1)
                return username.rstrip('/')
        return None
    
    def scroll_and_load_posts(self, target_posts: int = 30):
        """Scroll down to load posts"""
        posts_loaded = 0
        scroll_attempts = 0
        max_scroll_attempts = 20
        
        while posts_loaded < target_posts and scroll_attempts < max_scroll_attempts:
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)
            
            current_posts = len(self.driver.find_elements(By.XPATH, "//article//a[contains(@href, '/p/')]"))
            
            if current_posts > posts_loaded:
                posts_loaded = current_posts
                logger.info(f"Loaded {posts_loaded} posts")
            else:
                scroll_attempts += 1
            
            time.sleep(2)
    
    def extract_post_metrics(self, post_url: str) -> Dict:
        """Extract metrics from individual post"""
        metrics = {
            'likes': 0,
            'comments': 0,
            'total_engagement': 0
        }
        
        try:
            self.driver.execute_script(f"window.open('{post_url}', '_blank');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            time.sleep(3)
            
            try:
                likes_elements = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/liked_by/')]//span")
                if likes_elements:
                    likes_text = likes_elements[0].text.strip()
                    likes_numbers = re.findall(r'[\d,]+', likes_text)
                    if likes_numbers:
                        metrics['likes'] = int(likes_numbers[0].replace(',', ''))
            except Exception as e:
                logger.debug(f"Could not extract likes: {e}")
            
            try:
                comments_elements = self.driver.find_elements(By.XPATH, "//span[contains(text(), 'View all') and contains(text(), 'comment')]")
                if comments_elements:
                    comments_text = comments_elements[0].text
                    comments_numbers = re.findall(r'\d+', comments_text.replace(',', ''))
                    if comments_numbers:
                        metrics['comments'] = int(comments_numbers[0])
                else:
                    comment_elements = self.driver.find_elements(By.XPATH, "//div[@role='button']//span[contains(@class, 'comment')]")
                    metrics['comments'] = len(comment_elements)
            except Exception as e:
                logger.debug(f"Could not extract comments: {e}")
            
            metrics['total_engagement'] = metrics['likes'] + metrics['comments']
            
            self.driver.close()
            self.driver.switch_to.window(self.driver.window_handles[0])
            
        except Exception as e:
            logger.error(f"Error extracting post metrics: {e}")
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
        
        return metrics
    
    def extract_post_caption(self, post_url: str) -> str:
        """Extract caption from individual post"""
        caption = ""
        
        try:
            self.driver.execute_script(f"window.open('{post_url}', '_blank');")
            self.driver.switch_to.window(self.driver.window_handles[-1])
            time.sleep(3)
            
            caption_selectors = [
                "//article//div//span[contains(@class, 'caption')]",
                "//article//div[@data-testid='post-caption']//span",
                "//article//h1",
                "//meta[@property='og:description']"
            ]
            
            for selector in caption_selectors:
                try:
                    if selector.startswith("//meta"):
                        element = self.driver.find_element(By.XPATH, selector)
                        caption = element.get_attribute("content")
                    else:
                        elements = self.driver.find_elements(By.XPATH, selector)
                        if elements:
                            caption = ' '.join([elem.text.strip() for elem in elements if elem.text.strip()])
                    
                    if caption and len(caption) > 20:
                        break
                except NoSuchElementException:
                    continue
            
            self.driver.close()
            self.driver.switch_to.window(self.driver.window_handles[0])
            
        except Exception as e:
            logger.error(f"Error extracting caption: {e}")
            if len(self.driver.window_handles) > 1:
                self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
        
        return caption.strip()
    
    def scrape_profile_posts(self, profile_url: str, max_posts: int = 30) -> List[Dict]:
        """Scrape posts from Instagram profile"""
        try:
            username = self.extract_username_from_url(profile_url)
            if not username:
                logger.error(f"Could not extract username from {profile_url}")
                return []
            
            profile_page = f"{self.base_url}/{username}/"
            logger.info(f"Navigating to: {profile_page}")
            
            self.driver.get(profile_page)
            time.sleep(5)
            
            self.scroll_and_load_posts(max_posts)
            
            post_links = self.driver.find_elements(By.XPATH, "//article//a[contains(@href, '/p/')]")
            post_urls = [link.get_attribute('href') for link in post_links[:max_posts]]
            
            logger.info(f"Found {len(post_urls)} posts to scrape")
            
            extracted_posts = []
            
            for i, post_url in enumerate(post_urls):
                try:
                    logger.info(f"Processing post {i+1}/{len(post_urls)}: {post_url}")
                    
                    caption = self.extract_post_caption(post_url)
                    
                    if caption and len(caption) > 50:
                        metrics = self.extract_post_metrics(post_url)
                        
                        post_data = {
                            'post_url': post_url,
                            'caption': caption,
                            'caption_length': len(caption),
                            'metrics': metrics,
                            'post_index': i + 1,
                            'profile_url': profile_url,
                            'username': username,
                            'scraped_at': datetime.now().isoformat()
                        }
                        
                        extracted_posts.append(post_data)
                        logger.info(f"Extracted post with {len(caption)} character caption")
                    
                    time.sleep(2)
                    
                except Exception as e:
                    logger.error(f"Error processing post {i+1}: {e}")
                    continue
            
            extracted_posts.sort(key=lambda x: x['metrics']['total_engagement'], reverse=True)
            
            return extracted_posts
            
        except Exception as e:
            logger.error(f"Error scraping Instagram profile: {e}")
            return []
    
    def save_results(self, posts: List[Dict], filename: str = 'instagram_posts.json'):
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
    INSTAGRAM_USERNAME = "your_username"  # Replace with your Instagram username
    INSTAGRAM_PASSWORD = "your_password"  # Replace with your Instagram password
    PROFILE_URL = "https://www.instagram.com/target_profile/"  # Target profile
    
    scraper = InstagramScraper(headless=False)  # Set to True for headless mode
    
    try:
        if scraper.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD):
            posts = scraper.scrape_profile_posts(PROFILE_URL, max_posts=30)
            
            scraper.save_results(posts)
            
            print(f"Successfully scraped {len(posts)} posts")
            for i, post in enumerate(posts[:5]):  # Show top 5
                print(f"\nPost {i+1}:")
                print(f"Engagement: {post['metrics']['total_engagement']}")
                print(f"Caption length: {post['caption_length']} characters")
                print(f"Caption preview: {post['caption'][:150]}...")
        
    except Exception as e:
        logger.error(f"Instagram scraping failed: {e}")
    
    finally:
        scraper.close()