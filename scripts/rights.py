"""Conservative catalog shortlist only. Check source terms manually before use."""
import re


def eligible(license_text, withheld):
    label = str(license_text).strip().upper()
    return (str(withheld).strip().lower() in {"false", "0", "f"} and
            bool(re.fullmatch(r"(CC[ -]BY( [1-4]\.0)?|CC0( 1\.0)?|PUBLIC DOMAIN)", label)))
