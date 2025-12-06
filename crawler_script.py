
"""crawler_script.py

A lightweight focused web crawler implemented with Scrapy.

This script defines a small Scrapy spider to perform polite, depth-limited,
domain-restricted crawling and save fetched pages as HTML files on disk.

Usage (command-line):
    python crawler_script.py --start_url <URL> [--max_pages N] [--max_depth D] [--corpus_dir PATH]

Example:
    python crawler_script.py --start_url https://example.com --max_pages 50 --max_depth 3 --corpus_dir corpus

License: MIT (adapt/redistribute as needed)
"""

import argparse
import os
import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.exceptions import CloseSpider
from urllib.parse import urlparse

class CrawlerSpider(scrapy.Spider):
    """Simple focused Scrapy spider for saving pages to disk.

    The spider enforces:
    - a domain restriction (based on start_url unless overridden),
    - a maximum number of pages to save, and
    - a maximum crawl depth to avoid overly deep crawls.

    Parameters
    ----------
    start_url : str
        Seed URL where the crawl begins. Required.
    domain : str, optional
        Allowed domain(s) for crawling (defaults to netloc of start_url).
    max_pages : int, optional
        Maximum number of pages to save before stopping (default: 100).
    max_depth : int, optional
        Maximum crawl depth (default: 3).
    corpus_dir : str, optional
        Directory path where HTML files will be saved (default: 'corpus').

    Notes
    -----
    This class is used by ``run_crawler`` when running the spider via the
    Scrapy CrawlerProcess. Files are written in binary mode to preserve raw
    response body content.
    """

    name = 'crawler'

    def __init__(self, start_url=None, domain=None, max_pages=100, max_depth=3, corpus_dir='corpus', *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not start_url:
            raise ValueError("start_url is required")

        self.start_urls = [start_url]
        parsed_url = urlparse(start_url)
        # If domain isn't provided, restrict crawling to the start_url netloc
        self.allowed_domains = [domain or parsed_url.netloc]
        self.max_pages = int(max_pages)
        self.max_depth = int(max_depth)
        self.corpus_dir = corpus_dir
        self.page_count = 0

        # Ensure output directory exists
        os.makedirs(self.corpus_dir, exist_ok=True)

    def parse(self, response):
        """Parse a fetched page, save it to disk, and follow child links.

        This is the main parsing routine invoked by Scrapy for each response.
        It saves the raw HTML response body to a file and yields follow-up
        requests for anchor links (if depth < max_depth).

        Parameters
        ----------
        response : scrapy.http.Response
            The response object produced by Scrapy for the fetched URL.

        Yields
        ------
        scrapy.Request
            Follow-up requests for discovered URLs (if within depth limit).

        Raises
        ------
        scrapy.exceptions.CloseSpider
            Raised when the maximum number of saved pages (`max_pages`) is reached.
        """
        # Stop if we've already saved the maximum number of pages
        if self.page_count >= self.max_pages:
            raise CloseSpider(f"Reached max_pages limit: {self.max_pages}")

        # Create a filesystem-friendly filename for the page
        filename = response.url.replace('https://', '').replace('http://', '').replace('/', '_').rstrip('_') + '.html'
        if not filename or filename.endswith('.html') == False:
            filename = 'index.html'
        filepath = os.path.join(self.corpus_dir, filename)

        # Save raw response body. Use binary write to preserve bytes.
        with open(filepath, 'wb') as f:
            f.write(response.body)

        self.page_count += 1
        self.logger.info(f"Saved page {self.page_count}/{self.max_pages}: {response.url}")

        # Respect depth limit when following anchors
        current_depth = response.meta.get('depth', 0)
        if current_depth < self.max_depth:
            for href in response.css('a::attr(href)').getall():
                if href and not href.startswith(('javascript:', 'mailto:', 'tel:', '#', 'data:')):
                    yield response.follow(href, callback=self.parse)

def run_crawler(start_url, max_pages=100, max_depth=3, corpus_dir='corpus'):
    """Run the Scrapy crawler with polite settings and save output to disk.

    This function configures a CrawlerProcess with sensible defaults that
    enforce robots.txt compliance, AutoThrottle, and single concurrency to be
    polite to target servers.

    Parameters
    ----------
    start_url : str
        Seed URL where the crawl begins.
    max_pages : int, optional
        Maximum number of pages to save (default: 100).
    max_depth : int, optional
        Maximum crawl depth (default: 3).
    corpus_dir : str, optional
        Directory path where HTML files will be written (default: 'corpus').

    Returns
    -------
    None
        This function blocks until the crawl completes and writes files to disk.
    """
    process = CrawlerProcess(settings={
        'ROBOTSTXT_OBEY': True,
        'AUTOTHROTTLE_ENABLED': True,
        'AUTOTHROTTLE_START_DELAY': 5.0,
        'AUTOTHROTTLE_MAX_DELAY': 60.0,
        'AUTOTHROTTLE_TARGET_CONCURRENCY': 1.0,
        'DEPTH_PRIORITY': 1,
        'LOG_LEVEL': 'INFO',
    })
    process.crawl(CrawlerSpider, start_url=start_url, max_pages=max_pages, max_depth=max_depth, corpus_dir=corpus_dir)
    process.start()

if __name__ == '__main__':
    # CLI entrypoint for running the crawler as a standalone script.
    parser = argparse.ArgumentParser(description='Run Scrapy Crawler')
    parser.add_argument('--start_url', required=True, help='Seed URL')
    parser.add_argument('--max_pages', default=100, type=int, help='Maximum number of pages to fetch and save')
    parser.add_argument('--max_depth', default=3, type=int, help='Max crawl depth for following links')
    parser.add_argument('--corpus_dir', default='corpus', help='Output directory to save HTML files')
    args = parser.parse_args()

    # Execute crawler with parsed CLI arguments
    run_crawler(args.start_url, args.max_pages, args.max_depth, args.corpus_dir)
