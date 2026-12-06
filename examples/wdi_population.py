"""Resolve a GRDR population variable and fetch two US observations from WDI."""

import json
import sys
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import urlopen


VARIABLES_URL = (
    "https://raw.githubusercontent.com/yangyuezh/grdr-core-version-archive-oss/"
    "4623a180c3db1413152ec8e7225777b8f8a8733d/registry/variables.jsonl"
)
CONCEPT = "grdr:construct:population-size"
DATASET = "grdr:dataset:world-development-indicators"
YEARS = ("2023", "2024")


def resolve_population():
    with urlopen(VARIABLES_URL, timeout=30) as response:
        variables = [json.loads(line) for line in response if line.strip()]
    matches = [
        variable for variable in variables
        if CONCEPT in variable["construct_ids"] and DATASET in variable["dataset_ids"]
    ]
    if len(matches) != 1:
        raise ValueError("Expected one WDI population-size variable in the pinned GRDR registry")
    return matches[0]


def fetch_population(indicator):
    query = urlencode({"source": "2", "date": ":".join(YEARS), "format": "json"})
    url = f"https://api.worldbank.org/v2/country/USA/indicator/{quote(indicator, safe='')}?{query}"
    with urlopen(url, timeout=30) as response:
        payload = json.load(response)
    if not isinstance(payload, list) or len(payload) != 2 or not isinstance(payload[1], list):
        raise ValueError("The World Bank API returned no observation list")
    metadata, rows = payload
    if str(metadata.get("sourceid")) != "2":
        raise ValueError("Expected World Development Indicators (World Bank source 2)")
    population = {}
    for row in rows:
        year, value = row["date"], row["value"]
        if row["countryiso3code"] != "USA" or row["indicator"]["id"] != indicator:
            raise ValueError("Unexpected country or indicator in the API response")
        if year not in YEARS or year in population or type(value) is not int or value < 0:
            raise ValueError(f"Unexpected, duplicate, or missing population observation for {year}")
        population[year] = value
    if set(population) != set(YEARS):
        raise ValueError("Expected one US population observation for each of 2023 and 2024")
    return population, metadata["lastupdated"], url


def main():
    variable = resolve_population()
    population, updated, url = fetch_population(variable["name"])
    print(f"{CONCEPT} -> {variable['id']} -> {variable['name']}")
    print(f"United States | {variable['label']} ({variable['unit']})")
    for year in YEARS:
        print(f"{year}  {population[year]:,}")
    print(f"World Bank source last updated: {updated}")
    print(f"Source: {url}")


if __name__ == "__main__":
    try:
        main()
    except (URLError, OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        sys.exit(f"Population example failed: {exc}")
