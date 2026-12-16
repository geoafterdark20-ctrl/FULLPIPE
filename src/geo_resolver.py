"""Step 5: Country, Sub-Region & Universal Flag GeoJSON Resolver."""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

WORLD_GEOJSON_URL = "https://raw.githubusercontent.com/johan/world.geo.json/master/countries.geo.json"

COUNTRY_ALIASES = {
    "usa": "united_states_of_america",
    "united_states": "united_states_of_america",
    "us": "united_states_of_america",
    "uk": "united_kingdom",
    "britain": "united_kingdom",
    "great_britain": "united_kingdom",
    "england": "united_kingdom",
    "russia": "russia",
    "russian_federation": "russia",
    "south_korea": "south_korea",
    "north_korea": "north_korea",
    "czechia": "czech_republic",
    "tanzania": "united_republic_of_tanzania",
    "dr_congo": "democratic_republic_of_the_congo",
    "drc": "democratic_republic_of_the_congo",
    "congo": "republic_of_the_congo",
    "serbia": "republic_of_serbia",
    "ivory_coast": "ivory_coast",
    "cote_divoire": "ivory_coast",
    "eswatini": "swaziland",
    "timor_leste": "east_timor",
}

ISO3_TO_ISO2 = {
    "AFG": "AF", "AGO": "AO", "ALB": "AL", "ARE": "AE", "ARG": "AR", "ARM": "AM",
    "AUS": "AU", "AUT": "AT", "AZE": "AZ", "BDI": "BI", "BEL": "BE", "BEN": "BJ",
    "BFA": "BF", "BGD": "BD", "BGR": "BG", "BHS": "BS", "BIH": "BA", "BLR": "BY",
    "BLZ": "BZ", "BOL": "BO", "BRA": "BR", "BRN": "BN", "BTN": "BT", "BWA": "BW",
    "CAF": "CF", "CAN": "CA", "CHE": "CH", "CHL": "CL", "CHN": "CN", "CIV": "CI",
    "CMR": "CM", "COD": "CD", "COG": "CG", "COL": "CO", "CRI": "CR", "CUB": "CU",
    "CYP": "CY", "CZE": "CZ", "DEU": "DE", "DJI": "DJ", "DNK": "DK", "DOM": "DO",
    "DZA": "DZ", "ECU": "EC", "EGY": "EG", "ERI": "ER", "ESP": "ES", "EST": "EE",
    "ETH": "ET", "FIN": "FI", "FJI": "FJ", "FRA": "FR", "GAB": "GA", "GBR": "GB",
    "GEO": "GE", "GHA": "GH", "GIN": "GN", "GMB": "GM", "GNB": "GW", "GNQ": "GQ",
    "GRC": "GR", "GRL": "GL", "GTM": "GT", "GUF": "FR", "GUY": "GY", "HND": "HN",
    "HRV": "HR", "HTI": "HT", "HUN": "HU", "IDN": "ID", "IND": "IN", "IRL": "IE",
    "IRN": "IR", "IRQ": "IQ", "ISL": "IS", "ISR": "IL", "ITA": "IT", "JAM": "JM",
    "JOR": "JO", "JPN": "JP", "KAZ": "KZ", "KEN": "KE", "KGZ": "KG", "KHM": "KH",
    "KOR": "KR", "KWT": "KW", "LAO": "LA", "LBN": "LB", "LBR": "LR", "LBY": "LY",
    "LKA": "LK", "LSO": "LS", "LTU": "LT", "LUX": "LU", "LVA": "LV", "MAR": "MA",
    "MDA": "MD", "MDG": "MG", "MEX": "MX", "MKD": "MK", "MLI": "ML", "MLT": "MT",
    "MMR": "MM", "MNE": "ME", "MNG": "MN", "MOZ": "MZ", "MRT": "MR", "MWI": "MW",
    "MYS": "MY", "NAM": "NA", "NER": "NE", "NGA": "NG", "NIC": "NI", "NLD": "NL",
    "NOR": "NO", "NPL": "NP", "NZL": "NZ", "OMN": "OM", "PAK": "PK", "PAN": "PA",
    "PER": "PE", "PHL": "PH", "PNG": "PG", "POL": "PL", "PRK": "KP", "PRT": "PT",
    "PRY": "PY", "QAT": "QA", "ROU": "RO", "RUS": "RU", "RWA": "RW", "SAU": "SA",
    "SDN": "SD", "SEN": "SN", "SLB": "SB", "SLE": "SL", "SLV": "SV", "SOM": "SO",
    "SRB": "RS", "SSD": "SS", "SUR": "SR", "SVK": "SK", "SVN": "SI", "SWE": "SE",
    "SWZ": "SZ", "SYR": "SY", "TCD": "TD", "TGO": "TG", "THA": "TH", "TJK": "TJ",
    "TKM": "TM", "TLS": "TL", "TTO": "TT", "TUN": "TN", "TUR": "TR", "TWN": "TW",
    "TZA": "TZ", "UGA": "UG", "UKR": "UA", "URY": "UY", "USA": "US", "UZB": "UZ",
    "VEN": "VE", "VNM": "VN", "VUT": "VU", "YEM": "YE", "ZAF": "ZA", "ZMB": "ZM",
    "ZWE": "ZW",
}


def slugify_key(name: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", (name or "").lower()).strip("_")
    return COUNTRY_ALIASES.get(s, s)


def _compute_centroid(polygons: List[List[List[float]]]) -> List[float]:
    largest = max(polygons, key=len)
    if not largest:
        return [0.0, 0.0]
    lngs = [pt[0] for pt in largest]
    lats = [pt[1] for pt in largest]
    return [round(sum(lngs) / len(lngs), 4), round(sum(lats) / len(lats), 4)]


def _extract_polygons(feat: Dict[str, Any]) -> List[List[List[float]]]:
    geom = feat.get("geometry") or {}
    gtype = geom.get("type")
    coords = geom.get("coordinates") or []
    polygons: List[List[List[float]]] = []
    if gtype == "Polygon" and coords:
        polygons.append(coords[0])
    elif gtype == "MultiPolygon":
        for poly in coords:
            if poly and poly[0]:
                polygons.append(poly[0])
    return polygons


def _filter_polygons_by_bbox(polygons: List[List[List[float]]], bbox: List[float]) -> List[List[List[float]]]:
    min_lng, min_lat, max_lng, max_lat = bbox
    kept: List[List[List[float]]] = []
    for ring in polygons:
        if not ring:
            continue
        c_lng = sum(p[0] for p in ring) / len(ring)
        c_lat = sum(p[1] for p in ring) / len(ring)
        if min_lng <= c_lng <= max_lng and min_lat <= c_lat <= max_lat:
            kept.append(ring)
    return kept or polygons


def resolve_shapes_for_storyboard(
    storyboard: Dict[str, Any],
    base_dir: Path,
    cfg: Dict[str, Any],
    log_fn: Optional[Any] = None,
) -> Dict[str, Any]:
    """Resolves exact GeoJSON polygons, centroids, sub-regions, and ISO2 flags."""
    proj_cfg = cfg.get("project") or {}
    world_path = base_dir / proj_cfg.get("world_geojson", "data/world_countries.geojson")
    sub_path = base_dir / proj_cfg.get("subregions_json", "data/subregions.json")

    if not world_path.exists():
        world_path.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(WORLD_GEOJSON_URL, timeout=30)
        r.raise_for_status()
        world_path.write_text(r.text, encoding="utf-8")

    world_data = json.loads(world_path.read_text(encoding="utf-8"))
    subregions_data = json.loads(sub_path.read_text(encoding="utf-8")) if sub_path.exists() else {}

    country_lookup: Dict[str, Dict[str, Any]] = {}
    for feat in world_data.get("features", []):
        props = feat.get("properties") or {}
        name = props.get("name") or props.get("ADMIN") or ""
        if name:
            country_lookup[slugify_key(name)] = feat

    resolved: Dict[str, Any] = {}

    for scene in storyboard.get("scenes", []):
        for hl in scene.get("highlights", []):
            raw = hl.get("country", "")
            key = slugify_key(raw)
            hl["country"] = key

            if key in resolved:
                if hl.get("style") == "flag" and not hl.get("flag") and resolved[key].get("iso2"):
                    hl["flag"] = resolved[key]["iso2"]
                continue

            # 1. Check subregions.json first (fixes Alaska, Hawaii, Holland, Great Plains, etc.)
            if key in subregions_data:
                spec = subregions_data[key]
                mode = spec.get("mode")
                if mode == "custom_polygon":
                    polys = spec.get("polygons") or []
                    resolved[key] = {
                        "center": spec.get("center") or _compute_centroid(polys),
                        "polygons": polys,
                        "iso2": spec.get("iso2", ""),
                    }
                    continue
                if mode == "bbox_filter":
                    src_key = slugify_key(spec.get("source_country", ""))
                    src_feat = country_lookup.get(src_key)
                    if src_feat:
                        all_polys = _extract_polygons(src_feat)
                        filtered = _filter_polygons_by_bbox(all_polys, spec["bbox"])
                        iso3 = str(src_feat.get("id") or "").upper()
                        iso2 = ISO3_TO_ISO2.get(iso3, "")
                        resolved[key] = {
                            "center": spec.get("center") or _compute_centroid(filtered),
                            "polygons": filtered,
                            "iso2": iso2,
                        }
                        if hl.get("style") == "flag" and not hl.get("flag") and iso2:
                            hl["flag"] = iso2
                        continue

            # 2. Match country in world_countries.geojson
            feat = country_lookup.get(key)
            if not feat:
                for cand_k, cand_f in country_lookup.items():
                    if key and (key in cand_k or cand_k in key):
                        feat = cand_f
                        break
            if not feat:
                if log_fn:
                    log_fn(f"  Warning: Could not resolve GeoJSON border for '{raw}' ({key})")
                continue

            polys = _extract_polygons(feat)
            if polys:
                iso3 = str(feat.get("id") or "").upper()
                iso2 = ISO3_TO_ISO2.get(iso3, "")
                resolved[key] = {
                    "center": _compute_centroid(polys),
                    "polygons": polys,
                    "iso2": iso2,
                }
                if hl.get("style") == "flag" and not hl.get("flag") and iso2:
                    hl["flag"] = iso2

    if log_fn:
        log_fn(f"Resolved {len(resolved)} crisp territory/sub-region GeoJSON shapes.")
    return resolved
