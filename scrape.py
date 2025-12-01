import os
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

# The main page URL
BASE_URL = "https://tendl.web.psi.ch/tendl_2025/neutron_html/neutron.html"
DOWNLOAD_FOLDER = "tendl_2025/neutron_html/"
MAX_DEPTH = 5  # recursion limit

visited = set()  # keep track of downloaded URLs

def safe_filename(url):
    """Generate a safe local filename from a URL."""
    parsed = urlparse(url)
    path = parsed.path.lstrip("/")
    if not path or path.endswith("/"):
        path += "index.html"
    return os.path.join(DOWNLOAD_FOLDER, path.replace("/", os.sep))

def download_url(url, depth=0):
    """Download a URL and rewrite links if it's HTML."""
    if url in visited or depth > MAX_DEPTH:
        return
    visited.add(url)

    local_path = safe_filename(url)
    os.makedirs(os.path.dirname(local_path), exist_ok=True)

    # Check if file already exists locally
    if os.path.exists(local_path):
        print(f"Skipping (already exists): {url}")
        
        # If it's HTML, we still need to process links for recursive downloads
        content_type_from_ext = "text/html" if local_path.endswith(".html") else ""
        if content_type_from_ext == "text/html":
            try:
                with open(local_path, "r", encoding="utf-8") as f:
                    soup = BeautifulSoup(f.read(), "html.parser")
                
                # Follow links to download missing files
                for tag in soup.find_all(["a", "img", "link", "script"]):
                    attr = "href" if tag.name in ["a", "link"] else "src"
                    if tag.has_attr(attr):
                        linked_url = urljoin(url, tag[attr])
                        download_url(linked_url, depth + 1)
            except Exception as e:
                print(f"Failed to parse existing file {local_path}: {e}")
        return

    try:
        print(f"Downloading: {url}")
        r = requests.get(url)
        r.raise_for_status()
    except Exception as e:
        print(f"Failed to download {url}: {e}")
        return

    content_type = r.headers.get("Content-Type", "")
    if "text/html" in content_type:
        # Parse HTML
        soup = BeautifulSoup(r.text, "html.parser")

        # Rewrite links to local files and recursively download them
        for tag in soup.find_all(["a", "img", "link", "script"]):
            attr = "href" if tag.name in ["a", "link"] else "src"
            if tag.has_attr(attr):
                linked_url = urljoin(url, tag[attr])
                download_url(linked_url, depth + 1)
                # Rewrite the link to local path
                tag[attr] = os.path.relpath(safe_filename(linked_url),
                                            os.path.dirname(local_path))

        # Save modified HTML locally
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(str(soup))
    else:
        # Save binary file
        with open(local_path, "wb") as f:
            f.write(r.content)

def main():
    os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)
    download_url(BASE_URL)
    print("Download complete!")

if __name__ == "__main__":
    main()