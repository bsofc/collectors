#!/usr/bin/env python3
import argparse
import json
import collections
import wdw_helpers
from typing import List, Dict, Any

def snowball_collect(start_name: str, target_count: int) -> List[Dict[str, Any]]:
    """
    Snowball sampling: BFS from starting celebrity.
    Returns list of celebrity records.
    """
    CACHE_PATH = "wdw_cache_snowball.json"
    
    cache = wdw_helpers.load_cache(CACHE_PATH)
    
    queue = collections.deque()
    start_slug = wdw_helpers.slugify_name(start_name)
    queue.append(start_slug)
    
    seen = set()
    results = []
    
    while queue and len(results) < target_count:
        current_slug = queue.popleft()
        
        if current_slug in seen:
            continue
            
        profile_url = wdw_helpers.build_profile_url_from_slug(current_slug)
        html = wdw_helpers.fetch_url(profile_url, cache, CACHE_PATH)
        
        if html is None:
            print(f"HTML not found for: {profile_url}")
            continue
        
        meta = wdw_helpers.extract_age_and_gender_from_profile(html)
        
        celeb_record = wdw_helpers.create_celeb_record(
            name=wdw_helpers.slug_to_display_name(current_slug),
            slug=current_slug,
            url=profile_url,
            meta=meta
        )
        results.append(celeb_record)
        seen.add(current_slug)
        
        if len(results) >= target_count:
            break
        
        partner_slugs = wdw_helpers.extract_partner_slugs_from_profile(html, current_slug)
    
        for pslug in partner_slugs:
            if pslug not in seen and pslug not in queue:
                queue.append(pslug)

    wdw_helpers.save_cache(cache, CACHE_PATH)
    return results

def main():
    parser = argparse.ArgumentParser(
        description="Collect celebrities via snowball sampling (BFS)."
    )
    parser.add_argument( "--start", type=str, required=True, help="Starting celebrity name (e.g., 'Justin Bieber')" )
    parser.add_argument( "--target", type=int, default=10, help="Target number of celebrities to collect")
    parser.add_argument("--output", type=str, default="snowball.json", help="Output JSON file path")
    
    args = parser.parse_args()
    
    celebs = snowball_collect(args.start, args.target)
    
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(celebs, f, indent=2)
    
    print(f"Snowball collection completed.")
    print(f"  Collected: {len(celebs)} celebrities")
    print(f"  Saved to: {args.output}")

if __name__ == "__main__":
    main()