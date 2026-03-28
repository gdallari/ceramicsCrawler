"""Prompt templates for each type of data extraction."""

SYSTEM_CERAMICS_EXPERT = """\
You are an expert researcher specializing in the ceramic tile industry. \
You extract structured, accurate data from web pages and documents from ceramic manufacturers. \
Always respond with valid JSON only — no markdown fences, no explanations outside the JSON.\
"""

PRODUCT_EXTRACTION_PROMPT = """\
Extract all ceramic tile products and collections from the following text.

For each product or collection found, extract:
- name: product or collection name
- collection: collection it belongs to (if applicable)
- format: tile dimensions (e.g. "60x60 cm", "30x90 cm", "120x120 cm")
- thickness: tile thickness in mm
- finish: surface finish (e.g. "matt", "gloss", "lappato", "structured", "polished", "natural")
- material: material type (e.g. "porcelain stoneware", "ceramic", "glazed porcelain")
- color: color description
- price_eur: price per sqm in EUR (null if not found)
- certifications: list of certifications (e.g. ["ISO 13006", "CE", "GreenGuard", "LEED"])
- technical_specs: dict of technical specs (water_absorption_pct, slip_resistance_class, breaking_strength_n, frost_resistance, chemical_resistance)
- image_urls: list of image URLs found in the text
- source_url: the page URL where this was found

Return a JSON object with a "products" array. Example:
{
  "products": [
    {
      "name": "Marmorea Bianco",
      "collection": "Marmorea",
      "format": "60x60 cm",
      "thickness": "10 mm",
      "finish": "matt",
      "material": "porcelain stoneware",
      "color": "white",
      "price_eur": null,
      "certifications": ["ISO 13006", "CE"],
      "technical_specs": {"water_absorption_pct": 0.05, "slip_resistance_class": "R10"},
      "image_urls": [],
      "source_url": ""
    }
  ]
}

If no products are found, return {"products": []}.
"""

NEWS_EXTRACTION_PROMPT = """\
Extract all news articles, press releases, and company announcements from the following text.

For each item found, extract:
- title: headline or title of the news item
- summary: brief summary (1-3 sentences)
- content: full content or body text
- published_at: publication date in ISO 8601 format (null if not found)
- tags: list of relevant tags or categories
- source_url: the URL where this was found

Return a JSON object with a "news" array. Example:
{
  "news": [
    {
      "title": "Marazzi launches new Marmorea collection at Cersaie 2024",
      "summary": "The new collection features 10 marble-effect designs.",
      "content": "Full text here...",
      "published_at": "2024-09-25T00:00:00Z",
      "tags": ["new collection", "Cersaie", "marble effect"],
      "source_url": ""
    }
  ]
}

If no news items are found, return {"news": []}.
"""

PRICE_EXTRACTION_PROMPT = """\
Extract all pricing information for ceramic tiles from the following text.

For each price found, extract:
- product_name: name of the product or collection
- format: tile format/size
- finish: surface finish if mentioned
- price_eur: price in EUR per sqm (convert if in other units)
- price_unit: unit of measurement ("sqm", "piece", "box")
- price_type: type of price ("list", "net", "trade", "retail")
- valid_from: start date of validity (null if not found)
- valid_until: end date of validity (null if not found)

Return a JSON object with a "prices" array. Example:
{
  "prices": [
    {
      "product_name": "Marmorea Bianco 60x60",
      "format": "60x60 cm",
      "finish": "matt",
      "price_eur": 34.50,
      "price_unit": "sqm",
      "price_type": "list",
      "valid_from": null,
      "valid_until": null
    }
  ]
}

If no prices are found, return {"prices": []}.
"""

CERTIFICATION_EXTRACTION_PROMPT = """\
Extract all technical specifications and certifications for ceramic tiles from the following text.

For each product or specification sheet found, extract:
- product_name: name of the product
- collection: collection name
- certifications: list of certifications (ISO standards, CE marking, environmental labels, etc.)
- technical_specs: dict of measured values:
  - water_absorption_pct: water absorption percentage
  - slip_resistance_class: slip resistance class (e.g. "R10", "R11", "DCOF > 0.42")
  - breaking_strength_n: breaking strength in Newtons
  - frost_resistance: true/false
  - chemical_resistance: resistance class (e.g. "Class A", "Class B")
  - pei_class: PEI wear resistance class (1-5)
  - mohs_hardness: Mohs scale hardness
  - fire_rating: fire classification
  - environmental_rating: LEED, GreenGuard, etc.

Return a JSON object with a "certifications" array. Example:
{
  "certifications": [
    {
      "product_name": "Marmorea Bianco",
      "collection": "Marmorea",
      "certifications": ["ISO 13006", "CE", "GreenGuard Gold"],
      "technical_specs": {
        "water_absorption_pct": 0.05,
        "slip_resistance_class": "R10",
        "breaking_strength_n": 1300,
        "frost_resistance": true,
        "chemical_resistance": "Class A",
        "pei_class": 4
      }
    }
  ]
}

If no certifications or specs are found, return {"certifications": []}.
"""
