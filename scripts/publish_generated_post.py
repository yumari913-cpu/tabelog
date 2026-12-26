import argparse
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tabelog_insta.config import load_config
from tabelog_insta.instagram import InstagramClient
from scripts.mark_review_posted import mark_posted, read_rows
from scripts.select_next_review import store_key


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--raw-base-url", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--skip-story", action="store_true")
    parser.add_argument("--story-only", action="store_true")
    args = parser.parse_args()

    manifest_path = Path(args.manifest)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    raw_base = args.raw_base_url.rstrip("/")
    cover_url = f"{raw_base}/{manifest['cover_path']}"
    story_path = manifest.get("story_path")
    story_url = f"{raw_base}/{story_path}" if story_path else ""
    image_paths = manifest.get("image_paths", [])
    if image_paths:
        image_urls = [cover_url] + [f"{raw_base}/{path}" for path in image_paths[:9]]
    else:
        image_urls = [cover_url] + manifest.get("image_urls", [])[:9]

    if args.dry_run:
        print("DRY RUN")
        print(f"restaurant={manifest.get('restaurant_name')}")
        print(f"cover_url={cover_url}")
        if story_url:
            print(f"story_url={story_url}")
        print(f"images={len(image_urls)}")
        print(manifest.get("caption", ""))
        return

    client = InstagramClient(load_config())
    if not client.ready:
        raise SystemExit("IG_USER_ID and IG_ACCESS_TOKEN are required.")

    results = {}
    if not story_url and not args.skip_story:
        raise SystemExit("story_path is required unless --skip-story is set.")

    if args.story_only:
        results["story"] = client.publish_story(story_url)
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return

    ledger = Path("posted_review_urls.csv")
    review_url = manifest["review_url"]
    restaurant = manifest["restaurant_name"]
    key = store_key(restaurant)
    if any(
        row["レビューURL"].strip() == review_url
        or (key and store_key(row["店名"]) == key)
        for row in read_rows(ledger)
    ):
        raise SystemExit("Feed publication blocked: review or restaurant already posted.")
    results["feed"] = client.publish_carousel(image_urls, manifest.get("caption", ""))
    if os.environ.get("GITHUB_RUN_ID"):
        run_url = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
        today = datetime.now(timezone(timedelta(hours=9))).date().isoformat()
        mark_posted(ledger, review_url, restaurant, run_url, today)
    if story_url and not args.skip_story:
        results["story"] = client.publish_story(story_url)

    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
