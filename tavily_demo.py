import os
import ssl
import warnings
from typing import List

import certifi
from dotenv import load_dotenv

# Silence known non-fatal `langchain_tavily` warnings about pydantic field names
warnings.filterwarnings(
    "ignore",
    message='Field name "output_schema" in "TavilyResearch" shadows an attribute in parent "BaseTool"',
    category=UserWarning,
    module=r"langchain_tavily\..*",
)
warnings.filterwarnings(
    "ignore",
    message='Field name "stream" in "TavilyResearch" shadows an attribute in parent "BaseTool"',
    category=UserWarning,
    module=r"langchain_tavily\..*",
)
from langchain_tavily import TavilyExtract, TavilyMap
from rich.console import Console
from rich.table import Table
from rich.panel import Panel


def main() -> None:
    load_dotenv()

    # Configure SSL to use certifi certificates
    ssl.create_default_context(cafile=certifi.where())
    os.environ["SSL_CERT_FILE"] = certifi.where()
    os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

    console = Console()

    tavily_map = TavilyMap(
        max_depth=5,  # Crawl up to 5 levels deep
        max_breadth=20,  # Crawl up to 20 pages per level
        max_pages=500,  # Crawl at most 500 pages
    )

    demo_url = "https://docs.langchain.com/oss/python/langchain/overview"

    console.print(f"[bold green]Crawling documentation from {demo_url}")
    console.print(
        "[bold green]Crawling up to 5 levels deep, up to 20 pages per level, and at most 500 pages"
    )
    console.print("This may take a few minutes...")

    site_map = tavily_map.invoke({"url": demo_url})

    urls: List[str] = site_map.get("results", [])
    console.print(f"[bold green]Found {len(urls)} pages in the site map")

    # Show first 10 URLs as example
    url_table = Table.grid(padding=(0, 1))
    for url in urls[:10]:
        url_table.add_row(url)
    console.print(Panel(url_table, title="Site Map"))

    if len(urls) > 10:
        console.print("[bold yellow]...and more")

    tavily_extract = TavilyExtract()

    interesting_urls = urls[:20]
    console.print(f"[bold green]Extracting content from {len(interesting_urls)} pages")

    extraction_result = tavily_extract.invoke({"urls": interesting_urls})
    extracted_content = extraction_result.get("results", [])
    console.print(f"[bold green]Extracted {len(extracted_content)} pages")

    for i, result in enumerate(extracted_content):
        console.print(f"[bold green]{result['url']}")
        console.print(result["raw_content"][:100] + "...")

        panel_content = f"[bold green]{result['url']}\n{result['raw_content']}"
        console.print(Panel(panel_content, title=f"Document: {i}", border_style="blue"))
        print()

if __name__ == "__main__":
    main()




