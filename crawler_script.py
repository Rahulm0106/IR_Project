
import argparse
import os
import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.exceptions import CloseSpider
from urllib.parse import urlparse

class CrawlerSpider(scrapy.Spider):
    name = 'crawler'
    
    def __init__(self, start_url=None, domain=None, max_pages=100, max_depth=3, corpus_dir='corpus', *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not start_url:
            raise ValueError("start_url is required")
        
        self.start_urls = [start_url]
        parsed_url = urlparse(start_url)
        self.allowed_domains = [domain or parsed_url.netloc]
        self.max_pages = int(max_pages)
        self.max_depth = int(max_depth)
        self.corpus_dir = corpus_dir
        self.page_count = 0
        os.makedirs(self.corpus_dir, exist_ok=True)
    
    def parse(self, response):
        if self.page_count >= self.max_pages:
            raise CloseSpider(f"Reached max_pages limit: {self.max_pages}")
        
        filename = response.url.replace('https://', '').replace('http://', '').replace('/', '_').rstrip('_') + '.html'
        if not filename:
            filename = 'index.html'
        filepath = os.path.join(self.corpus_dir, filename)
        
        with open(filepath, 'wb') as f:
            f.write(response.body)
        
        self.page_count += 1
        self.logger.info(f"Saved page {self.page_count}/{self.max_pages}: {response.url}")
        
        current_depth = response.meta.get('depth', 0)
        if current_depth < self.max_depth:
            for href in response.css('a::attr(href)').getall():
                yield response.follow(href, callback=self.parse)

def run_crawler(start_url, max_pages=100, max_depth=3, corpus_dir='corpus'):
    process = CrawlerProcess(settings={
        'ROBOTSTXT_OBEY': True,
        'AUTOTHROTTLE_ENABLED': True,
        'AUTOTHROTTLE_START_DELAY': 5.0,
        'AUTOTHROTTLE_MAX_DELAY': 60.0,
        'AUTOTHROTTLE_TARGET_CONCURRENCY': 1.0,
        'DEPTH_PRIORITY': 1,
        'SCHEDULER_DISK_QUEUE': 'scrapy.squeues.PickleFifoDiskQueue',
        'SCHEDULER_MEMORY_QUEUE': 'scrapy.squeues.FifoMemoryQueue',
        'LOG_LEVEL': 'INFO',  # Adjust logging if needed
    })
    process.crawl(CrawlerSpider, start_url=start_url, max_pages=max_pages, max_depth=max_depth, corpus_dir=corpus_dir)
    process.start()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Run Scrapy Crawler')
    parser.add_argument('--start_url', required=True, help='Seed URL to start crawling')
    parser.add_argument('--max_pages', default=100, type=int, help='Max pages to crawl')
    parser.add_argument('--max_depth', default=3, type=int, help='Max crawl depth')
    parser.add_argument('--corpus_dir', default='corpus', help='Directory to save HTML files')
    args = parser.parse_args()
    
    run_crawler(args.start_url, args.max_pages, args.max_depth, args.corpus_dir)
