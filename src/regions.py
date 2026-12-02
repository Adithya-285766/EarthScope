"""
Region and geographical-zone assignment
=======================================
USGS gives each event a free-text `place`, e.g.
    "98 km SSE of Perryville, Alaska"
    "south of the Fiji Islands"
    "northern Mid-Atlantic Ridge"

We turn that into two clean analytical columns:

    region : the country / island group / ocean feature  (e.g. "United States", "Fiji",
             "Mid-Atlantic Ridge")  -> used for "most active region" and the region filter
    zone   : a broad geographical zone (continent or ocean)  -> used for zone comparison

Method (fully rule-based and transparent, so it can be explained in the viva):
 1. Take the text after the last comma (USGS puts the country/area there).
 2. Strip directional prefixes ("south of the", "off the coast of", "northern" ...)
    and the suffix " region".
 3. Apply an alias table (e.g. "CA" -> "United States", "Fiji Islands" -> "Fiji").
 4. Look the clean region up in a zone table. Ocean features (Ridge, Rise, Sea, ...)
    go to an ocean zone using keyword rules.
 5. Anything still unknown gets its zone from latitude/longitude boxes (fallback).
"""

import re

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- #
# Step 2: prefixes to remove
# --------------------------------------------------------------------------- #
_PREFIX = re.compile(
    r"^(?:(?:far |off )?"
    r"(?:north|south|east|west|northern|southern|eastern|western|central|"
    r"northeast|northwest|southeast|southwest|northeastern|northwestern|"
    r"southeastern|southwestern)(?: of)?(?: the)? |"
    r"off the (?:\w+ )?coast of (?:the )?|near the (?:\w+ )?coast of (?:the )?|the )",
    flags=re.IGNORECASE,
)

# Proper names that genuinely START with a direction word - never strip these.
PROTECTED = {
    "South Africa", "North Korea", "South Korea", "South Sudan", "North Macedonia",
    "Northern Mariana Islands", "Central America", "Central African Republic",
    "South Sandwich Islands", "South Georgia Island", "South Shetland Islands",
    "East Timor", "North Island of New Zealand", "South Island of New Zealand",
    "East Pacific Rise", "West Chile Rise", "Southeastern Alaska",
}

US_STATES = {
    "Alaska", "California", "Hawaii", "Oregon", "Nevada", "Washington", "Idaho",
    "Texas", "Oklahoma", "Wyoming", "Utah", "Montana", "Colorado", "New Mexico",
    "Arizona", "Virginia", "Kansas", "Louisiana", "Illinois", "New York", "Indiana",
    "Alabama", "Arkansas", "Maine", "Maryland", "Carolina", "New Jersey",
    "CA", "AK", "NV", "OR", "the United States", "United States",
    "Alaska Peninsula", "Aleutian Islands", "Southeastern Alaska", "Gulf of Alaska",
    "Hawaiian Islands", "Northern California", "Vancouver Island_US",
}

# Step 3: aliases -> canonical region name
ALIASES = {
    "Fiji Islands": "Fiji",
    "Sandwich Islands": "South Sandwich Islands",
    "Georgia Island": "South Georgia Island",
    "Shetland Islands": "South Shetland Islands",
    "Burma (Myanmar)": "Myanmar", "Burma": "Myanmar",
    "Xizang": "China", "Xizang-Qinghai border": "China", "Tibetan Plateau": "China",
    "Xinjiang-Xizang border": "China",
    "Sumatra": "Indonesia", "northern Sumatra": "Indonesia", "Timor": "Timor Leste",
    "Philippine Islands": "Philippines",
    "North Island of New Zealand": "New Zealand", "the North Island of New Zealand": "New Zealand",
    "the South Island of New Zealand": "New Zealand", "Island of New Zealand": "New Zealand",
    "Federated States of Micronesia": "Micronesia",
    "Mariana Islands": "Northern Mariana Islands",
    "Samoa Islands": "Samoa",
    "Svalbard": "Svalbard and Jan Mayen", "Jan Mayen Island": "Svalbard and Jan Mayen",
    "Mauritius - Reunion": "Mauritius", "Reunion": "Mauritius",
    "MX": "Mexico", "Cape Verde": "Cabo Verde",
    # "south of Africa" / "southwest of Africa" are OCEAN events (Southwest Indian Ridge)
    "Africa": "Ocean south of Africa",
    "South Island of New Zealand": "New Zealand", "North Macedonia": "Macedonia",
    "East Timor": "Timor Leste", "Kahramanmaras": "Turkey", "New Ireland": "Papua New Guinea",
    "Xinjiang": "China", "Sumatra - Andaman Islands": "Indonesia",
    "Tokachi-Oki": "Japan", "Wharton Basin": "Indian Ocean", "Hubbard Glacier": "United States",
    "Ridgecrest": "United States", "Lake Almanor": "United States",
    "Indian Ridge": "Indian Ocean Ridges", "Mid-Indian Ridge": "Indian Ocean Ridges",
    "Indian-Antarctic Ridge": "Indian Ocean Ridges", "Carlsberg Ridge": "Indian Ocean Ridges",
    "Indian Ocean Triple Junction": "Indian Ocean Ridges",
    "Reykjanes Ridge": "Mid-Atlantic Ridge",
    "Chile Rise": "East Pacific Rise", "Galapagos Triple Junction": "East Pacific Rise",
    "Peru": "Peru", "central Peru": "Peru", "northern Peru": "Peru", "southern Peru": "Peru",
    "central Chile": "Chile", "western Turkey": "Turkey", "southeastern Iran": "Iran",
}

# Step 4: region -> zone
ZONES = {
    "Asia": [
        "Indonesia", "Japan", "Philippines", "China", "India", "Taiwan", "Timor Leste",
        "Iran", "Afghanistan", "Pakistan", "Tajikistan", "Myanmar", "Nepal", "Kyrgyzstan",
        "Kuril Islands", "Mongolia", "Kazakhstan", "Turkmenistan", "Iraq", "Azerbaijan",
        "Uzbekistan", "Yemen", "Saudi Arabia", "Bangladesh", "Vietnam", "Malaysia",
        "Laos", "Thailand", "Oman", "Bhutan", "Syria", "Armenia", "Georgia",
        "North Korea", "South Korea", "Israel", "Jordan", "Kuwait", "Lebanon", "Sri Lanka",
        "United Arab Emirates", "Kashmir", "Palestinian Territory", "Cyprus", "Maldives",
        "Izu Islands", "Volcano Islands", "Turkey", "Sea of Japan", "Sea of Okhotsk",
        "Molucca Sea", "Banda Sea", "Celebes Sea", "Flores Sea", "Bay of Bengal",
        "Philippine Sea", "Java Sea", "Bali Sea", "Savu Sea", "China Sea", "Gulf of Thailand",
        "Caspian Sea", "Russia", "Severnaya Zemlya", "Laptev Sea", "New Siberian Islands",
    ],
    "Oceania & Pacific Islands": [
        "Papua New Guinea", "Tonga", "Vanuatu", "Kermadec Islands", "Solomon Islands",
        "New Zealand", "Fiji", "Northern Mariana Islands", "Guam", "New Caledonia",
        "Loyalty Islands", "Micronesia", "Wallis and Futuna", "Australia", "Samoa",
        "Palau", "Santa Cruz Islands", "D'Entrecasteaux Islands", "American Samoa",
        "Kiribati", "Tasmania", "French Polynesia", "Pitcairn Islands", "Marshall Islands",
        "Tokelau", "Chatham Islands", "Tuvalu", "Bismarck Sea", "Arafura Sea", "Timor Sea",
        "Macquarie Island",
    ],
    "South America": [
        "Chile", "Peru", "Argentina", "Colombia", "Ecuador", "Bolivia", "Venezuela",
        "Brazil", "Guyana", "French Guiana", "Falkland Islands", "Juan Fernandez Islands",
        "Chile-Argentina border", "Chile-Bolivia border", "Peru-Ecuador border",
        "Colombia-Ecuador border", "Peru-Brazil border", "Peru-Bolivia border",
        "Galapagos Islands", "Easter Island",
    ],
    "North America": [
        "United States", "Canada", "Mexico", "Greenland", "Revilla Gigedo Islands",
        "Gulf of California", "Gulf of America", "Bering Sea", "Beaufort Sea",
        "Saint Pierre and Miquelon", "Bermuda",
    ],
    "Central America & Caribbean": [
        "Guatemala", "Nicaragua", "El Salvador", "Panama", "Costa Rica", "Honduras",
        "Dominican Republic", "Haiti", "Puerto Rico", "U.S. Virgin Islands", "Guadeloupe",
        "Central America", "Antigua and Barbuda", "Trinidad and Tobago", "Cuba",
        "Martinique", "Cayman Islands", "Dominica", "Barbados", "Anguilla", "Jamaica",
        "Leeward Islands", "Saint Lucia", "Grenada", "Saint Kitts and Nevis",
        "Saint Eustatius and Saba", "Saint Vincent and the Grenadines", "Virgin Islands",
        "Mona Passage", "Bahamas", "Caribbean Sea", "Panama-Costa Rica border",
        "Mexico-Guatemala border", "Panama-Colombia border",
    ],
    "Europe": [
        "Greece", "Italy", "Iceland", "Portugal", "Romania", "Albania", "Poland",
        "Croatia", "Spain", "France", "Bosnia and Herzegovina", "Malta", "Bulgaria",
        "Montenegro", "Norway", "Macedonia", "Ukraine", "Serbia", "United Kingdom",
        "Austria", "Germany", "Kosovo", "Slovenia", "Sweden", "Belgium", "Czechia",
        "Netherlands", "Switzerland", "Hungary", "Slovakia", "Svalbard and Jan Mayen",
        "Azores Islands", "Aegean Sea", "Ionian Sea", "Adriatic Sea", "Tyrrhenian Sea",
        "Ligurian Sea", "Mediterranean Sea", "Strait of Gibraltar", "Franz Josef Land",
        "Norwegian Sea", "Greenland Sea",
    ],
    "Africa": [
        "Africa", "Ethiopia", "Tanzania", "Somalia", "Djibouti", "Mayotte", "Algeria",
        "Democratic Republic of the Congo", "Morocco", "Zimbabwe", "Uganda", "Eritrea",
        "Malawi", "Mozambique", "Zambia", "Rwanda", "Sudan", "Madagascar", "Egypt",
        "Tunisia", "Namibia", "Botswana", "Burundi", "Comoros", "Libya", "Kenya", "Gabon",
        "Angola", "Mauritania", "Guinea", "Cabo Verde", "Equatorial Guinea",
        "South Africa", "Eswatini", "Nigeria", "Cameroon", "Senegal", "Lesotho", "Niger",
        "Sao Tome and Principe", "Central African Republic", "South Sudan", "Mauritius", "Socotra",
        "Gulf of Aden", "Red Sea", "Mozambique Channel", "Saint Helena",
    ],
    "Antarctic & Southern Ocean": [
        "South Sandwich Islands", "South Georgia Island", "South Shetland Islands",
        "Balleny Islands", "Scotia Sea", "Drake Passage", "Prince Edward Islands",
        "Bouvet Island", "Antarctica", "Crozet Islands", "French Southern Territories",
        "Pacific-Antarctic Ridge", "Ross Sea", "Kerguelen Plateau",
    ],
}
REGION_TO_ZONE = {r: z for z, regions in ZONES.items() for r in regions}

_OCEAN_KEYWORDS = re.compile(
    r"Ridge|Rise|Ocean|Fracture Zone|Triple Junction|Basin|Plateau|Archipelago|"
    r"Ascension Island|Tristan da Cunha|Sea$|Passage|Strait|Bay$",
    flags=re.IGNORECASE,
)


def _normalise_region(place: str) -> str:
    """Convert a raw USGS `place` string into a clean region name."""
    if not isinstance(place, str) or not place.strip():
        return "Unknown"
    text = place.split(", ")[-1].strip()
    # Named-event titles such as "2004 Sumatra - Andaman Islands Earthquake"
    text = re.sub(r"^\d{4} ", "", text)
    text = re.sub(r" (Earthquake|Aftershock|earthquake sequence|Earthquake Sequence)$", "", text)
    text = re.sub(r" region$", "", text).strip()
    # Strip direction prefixes repeatedly ("off the coast of southern Peru" -> "Peru")
    for _ in range(3):
        if text in PROTECTED or text in ALIASES:
            break
        stripped = _PREFIX.sub("", text, count=1).strip()
        if stripped == text:
            break
        text = stripped
    text = ALIASES.get(text, text)
    if text in US_STATES:
        return "United States"
    return text


def _zone_from_coordinates(lat: float, lon: float) -> str:
    """Fallback: assign a broad zone from latitude/longitude boxes."""
    if lat < -55:
        return "Antarctic & Southern Ocean"
    if -35 <= lat <= 37 and -20 <= lon <= 52:
        return "Africa"
    if 35 <= lat <= 72 and -25 <= lon <= 40:
        return "Europe"
    if lat > 0 and 40 < lon <= 180:
        return "Asia"
    if lat <= 0 and 95 <= lon <= 180:
        return "Oceania & Pacific Islands"
    if -60 <= lat <= 13 and -82 <= lon <= -34:
        return "South America"
    if 7 <= lat <= 23 and -92 <= lon <= -60:
        return "Central America & Caribbean"
    if lat > 13 and -170 <= lon <= -50:
        return "North America"
    return "Mid-Ocean Ridges & Open Ocean"


def assign_regions(df: pd.DataFrame) -> pd.DataFrame:
    """Add `region` and `zone` columns to the dataframe (returns a copy)."""
    out = df.copy()
    out["region"] = out["place"].map(_normalise_region)

    zone = out["region"].map(REGION_TO_ZONE)
    # Border regions ("Iran-Iraq border", "Chile-Argentina border"): use the first country
    first_country = (out["region"].str.replace(" border", "", regex=False)
                     .str.split(r"\s?-\s?", regex=True).str[0].str.strip())
    zone = zone.fillna(first_country.map(REGION_TO_ZONE))
    is_ocean_feature = zone.isna() & out["region"].str.contains(_OCEAN_KEYWORDS, na=False)
    zone = zone.mask(is_ocean_feature, "Mid-Ocean Ridges & Open Ocean")

    # Coordinate fallback for anything still unmapped
    missing = zone.isna()
    zone.loc[missing] = [
        _zone_from_coordinates(la, lo)
        for la, lo in zip(out.loc[missing, "latitude"], out.loc[missing, "longitude"])
    ]
    out["zone"] = zone.astype(str)
    out["zone_method"] = np.where(missing, "coordinates", "place-name")
    return out
