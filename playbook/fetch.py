"""Fetch the official trip files (about 60 MB). They are not stored in this repository.

    python -m playbook.fetch

Source: https://capitalbikeshare.com/system-data
"""
import urllib.request

from . import config as cfg

BUCKET = "https://s3.amazonaws.com/capitalbikeshare-data"


def main():
    cfg.RAW.mkdir(parents=True, exist_ok=True)
    for year in cfg.YEARS:
        name = f"{year}03-capitalbikeshare-tripdata.zip"
        target = cfg.RAW / name
        if target.exists():
            print("already here:", name)
            continue
        part = target.with_suffix(".part")                # a download that breaks off leaves no half file under the real name
        urllib.request.urlretrieve(f"{BUCKET}/{name}", part)
        part.rename(target)
        print("fetched:", name, f"{target.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
