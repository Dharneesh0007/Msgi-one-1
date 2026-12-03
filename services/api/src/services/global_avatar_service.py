"""
MSGI One — Global Connect Custom 3D Avatar & Opt-In Location Privacy Service
Stores per-user 3D avatar configurations and explicit opt-in location-sharing consent.
Never publishes user location by default; supports hidden, approximate city, precise,
pause, and full consent revocation.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from src.core.dependencies import AuthenticatedUser
from src.db.local_kv_store import load_namespace, save_item

# City coordinate lookup for local dev/fallback geographic projection
_CITY_COORDS: Dict[str, tuple[float, float, str]] = {
    "Tokyo": (35.6762, 139.6503, "Japan"),
    "Chennai": (13.0827, 80.2707, "India"),
    "Bengaluru": (12.9716, 77.5946, "India"),
    "London": (51.5072, -0.1276, "United Kingdom"),
    "San Francisco": (37.7749, -122.4194, "United States"),
    "Singapore": (1.3521, 103.8198, "Singapore"),
    "Berlin": (52.5200, 13.4050, "Germany"),
    "Toronto": (43.6532, -79.3832, "Canada"),
}

_AVATAR_STORE: Dict[str, Dict[str, Any]] = load_namespace("avatars")
_LOCATION_PREFS_STORE: Dict[str, Dict[str, Any]] = load_namespace("location_prefs")


def get_avatar_config(user_id: str) -> Dict[str, Any]:
    return _AVATAR_STORE.get(
        user_id,
        {
            "user_id": user_id,
            "base_style": "scholar",
            "skin_tone": "#D9A077",
            "hair_style": "short_wave",
            "outfit_color": "#0B1E3D",
            "accessory": "glasses",
            "pose": "idle",
            "show_on_globe": False,
            "updated_at": None,
        },
    )


def save_avatar_config(user: AuthenticatedUser, config: Dict[str, Any]) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()
    saved = {
        "user_id": user.id,
        "base_style": config.get("base_style", "scholar"),
        "skin_tone": config.get("skin_tone", "#D9A077"),
        "hair_style": config.get("hair_style", "short_wave"),
        "outfit_color": config.get("outfit_color", "#0B1E3D"),
        "accessory": config.get("accessory", "none"),
        "pose": config.get("pose", "idle"),
        "show_on_globe": bool(config.get("show_on_globe", False)),
        "updated_at": now_iso,
    }
    _AVATAR_STORE[user.id] = saved
    save_item("avatars", user.id, saved)
    return saved


def get_location_preferences(user_id: str) -> Dict[str, Any]:
    return _LOCATION_PREFS_STORE.get(
        user_id,
        {
            "user_id": user_id,
            "sharing_mode": "hidden",
            "paused": False,
            "consent_granted": False,
            "city": None,
            "country_name": None,
            "latitude": None,
            "longitude": None,
            "updated_at": None,
        },
    )


def update_location_preferences(
    user: AuthenticatedUser,
    sharing_mode: Literal["hidden", "city", "precise"],
    paused: bool = False,
    consent_granted: bool = False,
    city: Optional[str] = None,
    country_name: Optional[str] = None,
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
) -> Dict[str, Any]:
    now_iso = datetime.now(timezone.utc).isoformat()

    if sharing_mode == "hidden" or not consent_granted:
        rec = {
            "user_id": user.id,
            "sharing_mode": "hidden",
            "paused": paused,
            "consent_granted": False,
            "city": None,
            "country_name": None,
            "latitude": None,
            "longitude": None,
            "updated_at": now_iso,
        }
        _LOCATION_PREFS_STORE[user.id] = rec
        save_item("location_prefs", user.id, rec)
        return rec

    lat = latitude
    lon = longitude
    resolved_country = country_name
    if city and city in _CITY_COORDS and (lat is None or lon is None):
        lat, lon, default_country = _CITY_COORDS[city]
        resolved_country = resolved_country or default_country

    if sharing_mode == "city" and lat is not None and lon is not None:
        # Round to 1 decimal place (~11km city-level precision)
        lat = round(float(lat), 1)
        lon = round(float(lon), 1)

    rec = {
        "user_id": user.id,
        "sharing_mode": sharing_mode,
        "paused": paused,
        "consent_granted": True,
        "city": city,
        "country_name": resolved_country,
        "latitude": lat,
        "longitude": lon,
        "updated_at": now_iso,
    }
    _LOCATION_PREFS_STORE[user.id] = rec
    save_item("location_prefs", user.id, rec)
    return rec


def list_consented_dev_pins() -> List[Dict[str, Any]]:
    """Return consented real user pins + clearly tagged synthetic demo global pins."""
    pins: List[Dict[str, Any]] = []

    for uid, pref in _LOCATION_PREFS_STORE.items():
        if pref.get("sharing_mode") == "hidden" or pref.get("paused") or not pref.get("consent_granted"):
            continue
        if pref.get("latitude") is None or pref.get("longitude") is None:
            continue
        avatar = get_avatar_config(uid)
        pins.append(
            {
                "id": f"pin-{uid}",
                "user_id": uid,
                "full_name": "Verified Member",
                "city": pref.get("city") or "Shared Location",
                "country_name": pref.get("country_name") or "",
                "latitude": float(pref["latitude"]),
                "longitude": float(pref["longitude"]),
                "sharing_mode": pref["sharing_mode"],
                "location_source": "consented_live" if pref["sharing_mode"] == "precise" else "consented_city",
                "has_live_presence": pref["sharing_mode"] == "precise" and not pref.get("paused"),
                "industry": "Technology",
                "skills": ["Alumni Network"],
                "avatar": avatar if avatar.get("show_on_globe") else None,
                "is_synthetic": False,
            }
        )

    # Geographic synthetic demo pins for global cluster visualization (clearly tagged is_synthetic=True)
    demo_pins = [
        ("demo-chennai-1", "Karthik Subramanian (Demo)", "Chennai", "India", 13.0827, 80.2707, "Lead Architect", "Zoho Corp", 2018, "SaaS & Cloud", ["System Design", "Java", "AWS", "Microservices"]),
        ("demo-chennai-2", "Divya Krishnan (Demo)", "Chennai", "India", 13.0569, 80.2425, "Principal Data Scientist", "Freshworks", 2017, "AI & Data", ["Python", "MLOps", "NLP", "PyTorch"]),
        ("demo-chennai-3", "Surya Narayanan (Demo)", "Chennai", "India", 13.0067, 80.2206, "Product Engineering Lead", "PayPal India", 2019, "FinTech", ["TypeScript", "React", "Distributed Systems"]),
        ("demo-blr-1", "Rohan Verma (Demo)", "Bengaluru", "India", 12.9716, 77.5946, "Staff Platform Engineer", "Flipkart", 2020, "E-Commerce", ["Kubernetes", "Go", "Kafka"]),
        ("demo-blr-2", "Ananya Sharma (Demo)", "Bengaluru", "India", 12.9352, 77.6245, "AI Research Engineer", "Google DeepMind Partner", 2019, "AI & Data", ["LLM Systems", "Python", "JAX"]),
        ("demo-tokyo-1", "Kenji Sato (Demo)", "Tokyo", "Japan", 35.6762, 139.6503, "Staff AI Engineer", "Rakuten Symphony", 2021, "Telecom & AI", ["PyTorch", "Rust", "5G Edge"]),
        ("demo-tokyo-2", "Meera Sundaram (Demo)", "Tokyo", "Japan", 35.6895, 139.6917, "Robotics Software Lead", "Sony AI", 2018, "Robotics", ["C++", "ROS2", "Computer Vision"]),
        ("demo-sf-1", "Priya Sharma (Demo)", "San Francisco", "United States", 37.7749, -122.4194, "ML Systems Lead", "Anthropic Partner", 2019, "AI & Data", ["Distributed Training", "Python", "CUDA"]),
        ("demo-sf-2", "Vikramaditya Rao (Demo)", "San Francisco", "United States", 37.7897, -122.4014, "Staff Security Architect", "Stripe", 2016, "FinTech", ["AppSec", "Go", "Cryptography"]),
        ("demo-sf-3", "David Chen (Demo)", "San Francisco", "United States", 37.7599, -122.4148, "Senior Product Designer", "Figma", 2022, "Design & SaaS", ["Design Systems", "TypeScript", "WebGL"]),
        ("demo-london-1", "Arjun Menon (Demo)", "London", "United Kingdom", 51.5072, -0.1276, "Quantitative Developer", "Revolut", 2020, "FinTech", ["C++", "Python", "Low Latency"]),
        ("demo-london-2", "Lakshmi Venkat (Demo)", "London", "United Kingdom", 51.5155, -0.0922, "Cloud Security Lead", "Monzo", 2018, "FinTech", ["Kubernetes", "Terraform", "Zero Trust"]),
        ("demo-sg-1", "Neha Iyer (Demo)", "Singapore", "Singapore", 1.3521, 103.8198, "Cloud Solutions Architect", "Grab", 2022, "Mobility & Cloud", ["AWS", "Go", "Geo-Spatial"]),
        ("demo-berlin-1", "Aditya Kulkarni (Demo)", "Berlin", "Germany", 52.5200, 13.4050, "Autonomous Systems Eng", "Bosch Mobility", 2021, "Automotive & AI", ["C++", "Control Systems", "Python"]),
        ("demo-toronto-1", "Sneha Rajagopal (Demo)", "Toronto", "Canada", 43.6532, -79.3832, "Senior ML Engineer", "Cohere Partner", 2020, "AI & Data", ["NLP", "Transformers", "Python"]),
    ]
    for pid, name, city, country, lat, lon, title, comp, grad, industry, skills in demo_pins:
        pins.append(
            {
                "id": pid,
                "full_name": name,
                "city": city,
                "country_name": country,
                "latitude": lat,
                "longitude": lon,
                "current_title": title,
                "current_company": comp,
                "graduation_year": grad,
                "industry": industry,
                "skills": skills,
                "location_source": "synthetic_demo",
                "has_live_presence": False,
                "avatar": {"base_style": "engineer", "outfit_color": "#1A365D", "accessory": "glasses"},
                "is_synthetic": True,
            }
        )
    return pins
