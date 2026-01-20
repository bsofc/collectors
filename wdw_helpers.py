"""
Shared helper functions for snowball_collector.py and alphabet_collector.py
"""
import os
import json
import re
import time
import random
import string
import requests
from typing import Dict, Optional, List, Tuple, Any
from bs4 import BeautifulSoup

BASE_URL = "https://www.whosdatedwho.com"

def load_cache(cache_path: str) -> Dict[str, str]:
    """Load the cache file if it exists; otherwise return an empty dict."""
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_cache(cache: Dict[str, str], cache_path: str) -> None:
    """Save the given cache dictionary to disk."""
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=4, ensure_ascii=False)

def fetch_url(url: str, cache: Dict[str, str], cache_path: str, 
              delay_min: float = 0.1, delay_max: float = 0.5) -> Optional[str]:
    """
    Fetch HTML for a URL, using the cache to avoid re-downloading.
    Returns the HTML string or None if request fails.
    """
    # Check cache first
    if url in cache:
        return cache[url]
    
    # Be polite with delays
    request_delay_seconds = random.uniform(delay_min, delay_max)
    time.sleep(request_delay_seconds)
    
    try:
        # Make the HTTP request
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        resp = requests.get(url, headers=headers, timeout=10)
        
        if resp.status_code != 200:
            print(f"[WARN] Could not fetch {url} (status {resp.status_code})")
            return None
            
        html_text = resp.text
        cache[url] = html_text
        save_cache(cache, cache_path)
        return html_text
        
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Failed to fetch {url}: {e}")
        return None


def slugify_name(name: str) -> str:
    """'Justin Bieber' -> 'justin-bieber'"""
    name = name.strip().lower()
    name = re.sub(r"\s+", "-", name)
    name = re.sub(r"[^a-z0-9\-]", "", name)
    return name

def slug_to_display_name(slug: str) -> str:
    """Turn 'justin-bieber' -> 'Justin Bieber'."""
    name = slug.replace("-", " ")
    return name.title()

def build_profile_url_from_slug(slug: str, base_url: str = BASE_URL) -> str:
    """Build the URL to a celebrity profile from a slug."""
    return f"{base_url}/dating/{slug}"

def extract_html_between_tags(html: str, start_tag, end_tag) -> str:
    """
    Extract the raw HTML between two specified tags.
    """
    if not start_tag or not end_tag:
        return ""
    
    parts = []
    for elem in start_tag.next_siblings:
        if elem == end_tag:
            break
        parts.append(str(elem))
    
    return "".join(parts).strip()

def extract_age_and_gender_from_profile(html: str) -> Dict[str, Optional[Any]]:
    """
    Extract age and gender from profile HTML.
    Returns dict with keys 'age' and 'gender'.
    """
    soup = BeautifulSoup(html, "html.parser")
    age_val = None
    gender_val = None

    # Extract age
    age_related_text = soup.find("div", class_="ff-fact-box small age")
    if age_related_text:
        fact_div = age_related_text.find("div", class_="fact")
        if fact_div:
            age_text = fact_div.get_text(strip=True)
            if age_text.isdigit():
                age_val = int(age_text)

    # Extract gender from About section
    about_h4 = soup.find("h4", class_="ff-auto-about")
    contribute_h4 = soup.find("h4", class_="ff-auto-contribute")
    about_html = extract_html_between_tags(html, about_h4, contribute_h4)
    
    if about_html:
        about_lower = about_html.lower()
        if "she" in about_lower or "her" in about_lower or "hers" in about_lower:
            gender_val = "female"
        elif "he" in about_lower or "him" in about_lower or "his" in about_lower:
            gender_val = "male"

    return {"age": age_val, "gender": gender_val}

def parse_names_and_slugs_from_letter_page(html: str, per_letter: int, base_url: str = BASE_URL) -> Tuple[List[str], List[str]]:
    """
    Parse celebrity names and slugs from a letter page.
    Returns tuple of (names_list, slugs_list).
    """
    soup = BeautifulSoup(html, "html.parser")
    names = []
    slugs = []

    box = soup.find("div", class_="ff-box-grid ff-medium-square")
    if not box:
        return names, slugs

    for li in box.find_all("li"):
        link_a = li.find("a", href=True)
        if not link_a:
            continue
            
        name_div = link_a.find("div", class_="ff-name")
        link = link_a['href']
        
        if not name_div or not link.startswith(f"{base_url}/dating/"):
            continue
            
        name = name_div.get_text(strip=True)
        slug = link.replace(f"{base_url}/dating/", "").strip("/")
        
        names.append(name)
        slugs.append(slug)
        
        if len(names) >= per_letter:
            break
    
    return names[:per_letter], slugs[:per_letter]

def extract_partner_slugs_from_profile(html: str, current_slug: str, base_url: str = BASE_URL) -> List[str]:
    """
    Extract partner slugs from a profile page.
    """
    soup = BeautifulSoup(html, "html.parser")
    
    dating_history_h1 = soup.find("h1", style="font-size: 1.2rem;")
    if dating_history_h1 is None:
        current_partner_slugs = []

    relationships_h4 = soup.find("h4", class_="ff-auto-relationships")
    about_h4 = soup.find("h4", class_="ff-auto-about")
    if dating_history_h1 is None and relationships_h4 is None and about_h4 is None:
        return []

    current_relationship_html = None
    past_relationship_html = None

    if dating_history_h1 is not None and relationships_h4 is not None:
        current_relationship_html = extract_html_between_tags(
            html, dating_history_h1, relationships_h4
        )
    if relationships_h4 is not None and about_h4 is not None:
        past_relationship_html = extract_html_between_tags(
            html, relationships_h4, about_h4
        )

    # collect slugs
    partner_slugs = []

    def pull_slugs_from_html(html_:str):
        soup = BeautifulSoup(html_, "html.parser")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if not href.startswith("/dating/"): continue # only want links for people
            other_slug = href.replace("/dating/", "")
            # if self-loop, skip
            if other_slug == current_slug:
                continue
            partner_slugs.append(other_slug)

    if current_relationship_html:   
        pull_slugs_from_html(current_relationship_html)
    if past_relationship_html:
        pull_slugs_from_html(past_relationship_html)
    
    unique_slugs = list(set(partner_slugs))
    return unique_slugs


def create_celeb_record(name: str, slug: str, url: str, meta: Dict[str, Any]) -> Dict[str, Any]:
    """Create the dictionary."""
    return {
        "name": name,
        "slug": slug,
        "url": url,
        "age": meta.get("age"),
        "gender": meta.get("gender")
    }