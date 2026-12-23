import math
import ssl
from typing import List, Literal, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.core.rate_limit import limit_requests

router = APIRouter(prefix="/api/locations", tags=["Locations & Directions"])

NOMINATIM_HEADERS = {
    "User-Agent": "AI-Lost-Item-Finder/1.0 (local-app)",
    "Accept-Language": "en",
}


def _get_ssl_verify():
    """Use the OS native trust store on Windows when available so system CAs work."""
    try:
        import truststore

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        return True


class PlaceResult(BaseModel):
    display_name: str
    short_name: str
    latitude: float
    longitude: float
    place_type: str


class DirectionStep(BaseModel):
    instruction: str
    distance_meters: float
    duration_seconds: float


class DirectionsResponse(BaseModel):
    distance_km: float
    duration_minutes: float
    provider: str
    mode: str
    coordinates: List[List[float]]  # [[lat, lon], ...]
    steps: List[DirectionStep]


def _format_short_name(item: dict) -> str:
    addr = item.get("address") or {}
    parts = []
    for key in ("village", "town", "suburb", "neighbourhood", "city", "county", "state", "country"):
        val = addr.get(key)
        if val and val not in parts:
            parts.append(val)
        if len(parts) >= 3:
            break
    if parts:
        return ", ".join(parts)
    display = item.get("display_name") or ""
    return ", ".join([p.strip() for p in display.split(",")[:3] if p.strip()]) or display


def _haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _compass_bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> str:
    dl = math.radians(lon2 - lon1)
    p1, p2 = math.radians(lat1), math.radians(lat2)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    deg = (math.degrees(math.atan2(x, y)) + 360) % 360
    dirs = ["North", "North-East", "East", "South-East", "South", "South-West", "West", "North-West"]
    return dirs[round(deg / 45) % 8]


def _format_osrm_instruction(step: dict) -> str:
    maneuver = step.get("maneuver") or {}
    m_type = (maneuver.get("type") or "continue").replace("_", " ")
    modifier = maneuver.get("modifier") or ""
    road = step.get("name") or ""

    if m_type == "depart":
        base = "Start"
    elif m_type == "arrive":
        return "Arrive at the found item's live location"
    elif modifier:
        base = f"{m_type.capitalize()} {modifier}"
    else:
        base = m_type.capitalize()

    if road:
        return f"{base} onto {road}"
    return base


@router.get(
    "/search",
    response_model=List[PlaceResult],
    dependencies=[Depends(limit_requests("location_search", max_requests=30, window_seconds=60))],
)
async def search_places(
    q: str = Query(..., min_length=2, max_length=120),
    limit: int = Query(default=6, ge=1, le=10),
):
    """Search villages, towns, landmarks, and addresses using OpenStreetMap Nominatim."""
    query = q.strip()
    if len(query) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Search query must be at least 2 characters.",
        )

    try:
        async with httpx.AsyncClient(
            timeout=8.0, headers=NOMINATIM_HEADERS, verify=_get_ssl_verify()
        ) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={
                    "q": query,
                    "format": "jsonv2",
                    "addressdetails": 1,
                    "limit": limit,
                },
            )
            resp.raise_for_status()
            rows = resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Location search service is temporarily unavailable: {exc}",
        )

    results: List[PlaceResult] = []
    for row in rows:
        try:
            results.append(
                PlaceResult(
                    display_name=row.get("display_name", ""),
                    short_name=_format_short_name(row),
                    latitude=float(row["lat"]),
                    longitude=float(row["lon"]),
                    place_type=(row.get("type") or row.get("class") or "place").replace("_", " "),
                )
            )
        except (KeyError, TypeError, ValueError):
            continue
    return results


@router.get("/reverse", response_model=Optional[PlaceResult])
async def reverse_geocode(
    lat: float = Query(..., ge=-90.0, le=90.0),
    lon: float = Query(..., ge=-180.0, le=180.0),
):
    """Resolve GPS coordinates to a village, town, or street name."""
    try:
        async with httpx.AsyncClient(
            timeout=8.0, headers=NOMINATIM_HEADERS, verify=_get_ssl_verify()
        ) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={"lat": lat, "lon": lon, "format": "jsonv2", "addressdetails": 1},
            )
            resp.raise_for_status()
            row = resp.json()
    except httpx.HTTPError:
        return None

    if not row or "lat" not in row or "lon" not in row:
        return None

    return PlaceResult(
        display_name=row.get("display_name", f"{lat:.5f}, {lon:.5f}"),
        short_name=_format_short_name(row),
        latitude=float(row["lat"]),
        longitude=float(row["lon"]),
        place_type=(row.get("type") or "location").replace("_", " "),
    )


@router.get("/directions", response_model=DirectionsResponse)
async def get_live_directions(
    from_lat: float = Query(..., ge=-90.0, le=90.0),
    from_lon: float = Query(..., ge=-180.0, le=180.0),
    to_lat: float = Query(..., ge=-90.0, le=90.0),
    to_lon: float = Query(..., ge=-180.0, le=180.0),
    mode: Literal["driving", "walking", "cycling"] = Query(default="driving"),
):
    """Compute route geometry and turn-by-turn directions from origin to found item live location."""
    profile_map = {"driving": "driving", "walking": "foot", "cycling": "bike"}
    profile = profile_map[mode]
    osrm_url = (
        f"https://router.project-osrm.org/route/v1/{profile}/"
        f"{from_lon},{from_lat};{to_lon},{to_lat}"
    )

    try:
        async with httpx.AsyncClient(
            timeout=8.0, headers=NOMINATIM_HEADERS, verify=_get_ssl_verify()
        ) as client:
            resp = await client.get(
                osrm_url,
                params={"overview": "full", "geometries": "geojson", "steps": "true"},
            )
            resp.raise_for_status()
            data = resp.json()

        routes = data.get("routes") or []
        if data.get("code") == "Ok" and routes:
            route = routes[0]
            coords = [[float(c[1]), float(c[0])] for c in route["geometry"]["coordinates"]]
            steps: List[DirectionStep] = []
            for leg in route.get("legs") or []:
                for st in leg.get("steps") or []:
                    steps.append(
                        DirectionStep(
                            instruction=_format_osrm_instruction(st),
                            distance_meters=round(float(st.get("distance", 0.0)), 1),
                            duration_seconds=round(float(st.get("duration", 0.0)), 1),
                        )
                    )
            return DirectionsResponse(
                distance_km=round(float(route["distance"]) / 1000.0, 2),
                duration_minutes=round(float(route["duration"]) / 60.0, 1),
                provider="osrm",
                mode=mode,
                coordinates=coords,
                steps=steps,
            )
    except Exception:
        pass

    # Clean offline/fallback straight-line distance & compass direction
    dist_km = round(_haversine_km(from_lat, from_lon, to_lat, to_lon), 2)
    speed_kmh = {"driving": 40.0, "cycling": 15.0, "walking": 5.0}[mode]
    duration_min = round((dist_km / speed_kmh) * 60.0, 1)
    bearing = _compass_bearing(from_lat, from_lon, to_lat, to_lon)

    return DirectionsResponse(
        distance_km=dist_km,
        duration_minutes=duration_min,
        provider="direct-fallback",
        mode=mode,
        coordinates=[[from_lat, from_lon], [to_lat, to_lon]],
        steps=[
            DirectionStep(
                instruction=f"Head {bearing} directly toward the found item's live location ({dist_km} km)",
                distance_meters=round(dist_km * 1000.0, 1),
                duration_seconds=round(duration_min * 60.0, 1),
            ),
            DirectionStep(
                instruction="Arrive at the found item's shared live location",
                distance_meters=0.0,
                duration_seconds=0.0,
            ),
        ],
    )
