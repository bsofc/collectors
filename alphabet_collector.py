#!/usr/bin/env python3
import argparse
import json
import string
import wdw_helpers
from typing import List, Dict, Any

def alphabet_collect(per_letter: int) -> List[Dict[str, Any]]:
    """
    Collect celebrities by sampling from each letter of the alphabet.
    Returns list of celebrity records.
    """
    CACHE_PATH = "wdw_cache_alphabet.json"
    
    cache = wdw_helpers.load_cache(CACHE_PATH)
    results = []
    
    for letter in string.ascii_lowercase:
        letter_url = f"{wdw_helpers.BASE_URL}/popular?letter={letter}"
        letter_html = wdw_helpers.fetch_url(letter_url, cache, CACHE_PATH)
        
        if letter_html is None:
            print(f"Could not fetch page for letter '{letter}'")
            continue
        
        names, slugs = wdw_helpers.parse_names_and_slugs_from_letter_page(
            letter_html, per_letter
        )
        
        for name, slug in zip(names, slugs):
            profile_url = wdw_helpers.build_profile_url_from_slug(slug)
            profile_html = wdw_helpers.fetch_url(profile_url, cache, CACHE_PATH)
            
            if profile_html is None:
                print(f"Could not fetch profile for {name}")
                continue
            
            meta = wdw_helpers.extract_age_and_gender_from_profile(profile_html)
            
            celeb_record = wdw_helpers.create_celeb_record(
                name=name,
                slug=slug,
                url=profile_url,
                meta=meta
            )
            results.append(celeb_record)

    wdw_helpers.save_cache(cache, CACHE_PATH)
    return results

def main():
    parser = argparse.ArgumentParser(
        description="Collect celebrities via alphabet sampling."
    )
    parser.add_argument("--per-letter", type=int, default=1, help="Number of celebrities to collect per letter")
    parser.add_argument("--output", type=str, default="alphabet.json", help="Output JSON file path")
    
    args = parser.parse_args()
    
    print(f"Starting alphabet collection ({args.per_letter} per letter)...")
    celebs = alphabet_collect(args.per_letter)
    
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(celebs, f, indent=2, ensure_ascii=False)
    
    print(f"Alphabet collection completed.")
    print(f"  Collected: {len(celebs)} celebrities")
    print(f"  Saved to: {args.output}")

if __name__ == "__main__":
    main()