import argparse
import csv
import unicodedata
from pathlib import Path


def store_key(name):
    return "".join(unicodedata.normalize("NFKC", name or "").casefold().split())


def read_csv(path):
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv-path", default="review_urls.csv")
    parser.add_argument("--posted-path", default="posted_review_urls.csv")
    args = parser.parse_args()

    review_rows = read_csv(Path(args.csv_path))
    posted_rows = read_csv(Path(args.posted_path))
    posted_urls = {row.get("レビューURL", "").strip() for row in posted_rows}
    posted_stores = {store_key(row.get("店名")) for row in posted_rows} - {""}

    next_row = None
    for row in review_rows:
        review_url = row.get("レビューURL", "").strip()
        if review_url and review_url not in posted_urls and store_key(row.get("店名")) not in posted_stores:
            next_row = row
            break

    if not next_row:
        print("has_next=false")
        return

    print("has_next=true")
    print(f"review_url={next_row.get('レビューURL', '').strip()}")
    print(f"restaurant_name={next_row.get('店名', '').strip()}")


if __name__ == "__main__":
    main()
