import json
import time
import re
from typing import List, Dict, Optional
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled
import logging

# --- Configuration ---
INPUT_JSON_FILE = 'youtube_urls.json'
OUTPUT_JSON_FILE = 'youtube_transcripts_output.json' # Using a new output file name
COOKIES_FILE = 'cookies.txt' 

# --- Set up logging ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class YouTubeTranscriptExtractor:
    """
    A robust class to extract transcripts from YouTube videos using authenticated requests.
    """
    def extract_video_id(self, url: str) -> Optional[str]:
        """
        Extracts the video ID from various YouTube URL formats.
        """
        url = url.strip()
        match = re.search(r"(?:v=|\/|be\/|embed\/|shorts\/|v\/|e\/|watch\?v=|\&v=)([^#\&\?]{11})", url)
        if match:
            return match.group(1)
        logger.error(f"Could not extract video ID from URL: {url}")
        return None

    def get_transcript(self, video_id: str) -> Optional[str]:
        """
        Fetches the transcript for a single video ID using cookies for authentication.
        """
        try:
            transcript_list = YouTubeTranscriptApi.get_transcript(video_id, cookies=COOKIES_FILE)
            return self.format_transcript(transcript_list)
        except TranscriptsDisabled:
            logger.warning(f"Transcripts are disabled for video ID: {video_id}")
            return None
        except NoTranscriptFound:
            logger.warning(f"No transcript could be found for video ID: {video_id}")
            return None
        except Exception as e:
            logger.error(f"An unexpected error occurred for video ID {video_id}: {e}")
            return None

    def format_transcript(self, transcript_data: List[Dict]) -> str:
        """
        Formats the raw transcript data into a single clean string.
        """
        return ' '.join([entry['text'] for entry in transcript_data]).replace('\n', ' ')

    def process_video_list(self, video_urls: List[str]):
        """
        Processes a list of YouTube URLs to extract and save their transcripts.
        """
        results = []
        for i, url in enumerate(video_urls, 1):
            logger.info(f"--- Processing video {i}/{len(video_urls)}: {url.strip()} ---")
            
            video_id = self.extract_video_id(url)
            if not video_id:
                continue

            transcript = self.get_transcript(video_id)
            
            if transcript:
                results.append({
                    'url': url.strip(),
                    'video_id': video_id,
                    'transcript': transcript
                })
                logger.info(f"SUCCESS: Transcript retrieved for video ID: {video_id}")
            else:
                logger.info(f"FAILURE: No transcript for video ID: {video_id}")
            
            time.sleep(2) 

        with open(OUTPUT_JSON_FILE, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=4, ensure_ascii=False)
        
        logger.info(f"--- All videos processed. Saved {len(results)} transcripts to {OUTPUT_JSON_FILE} ---")

def main():
    """
    Main function to run the YouTube transcript extractor.
    """
    try:
        with open(INPUT_JSON_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            urls = data.get('urls', [])
    except FileNotFoundError:
        logger.error(f"Error: The file '{INPUT_JSON_FILE}' was not found. Please create it.")
        return
    except json.JSONDecodeError as e:
        logger.error(f"Error: Could not decode JSON from '{INPUT_JSON_FILE}'. Error: {e}")
        return

    if not urls:
        logger.warning(f"No URLs found in '{INPUT_JSON_FILE}'. Please add URLs to process.")
        return
    
    extractor = YouTubeTranscriptExtractor()
    extractor.process_video_list(urls)

if __name__ == "__main__":
    main()