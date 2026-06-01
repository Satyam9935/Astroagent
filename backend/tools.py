import traceback
import ephem
from datetime import datetime
from geopy.geocoders import Nominatim
from langchain_core.tools import tool
from pydantic import BaseModel, Field

# Initialize the map locator
geolocator = Nominatim(user_agent="aradhana_astro_agent")

# Zodiac lookup array for Ephemeris math
ZODIAC_SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", 
                "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]

def get_zodiac_sign(lon):
    """Converts a longitudinal angle into a Zodiac sign."""
    # Convert ephem angle to degrees, then divide by 30 to get the sign index
    degrees = lon * 180.0 / ephem.pi
    return ZODIAC_SIGNS[int(degrees / 30.0) % 12]

# =========================================================
# STRICT SCHEMAS
# =========================================================
class GeocodeInput(BaseModel):
    city: str = Field(..., description="The exact name of the city.")

class ChartInput(BaseModel):
    dob: str = Field(..., description="Date of birth (YYYY-MM-DD).")
    tob: str = Field(..., description="Time of birth (HH:MM).")
    city: str = Field(..., description="The city of birth.")
    name: str = Field("", description="The name of the user.")

class TransitInput(BaseModel):
    city: str = Field(..., description="The user's current city to calculate transits.")

# =========================================================
# THE 3 REQUIRED TOOLS (WITH REAL MATH)
# =========================================================

@tool(args_schema=GeocodeInput)
def geocode_place(city: str) -> str:
    """Resolve a place name to latitude/longitude. Required for accurate chart math."""
    print(f"\n🌍 [TOOL CAUGHT] geocode_place called for: {city}")
    try:
        location = geolocator.geocode(city)
        if location:
            return f"Coordinates for {city}: Latitude {location.latitude}, Longitude {location.longitude}"
        return f"Could not find coordinates for {city}."
    except Exception as e:
        return f"Error geocoding city: {str(e)}"


@tool(args_schema=ChartInput)
def compute_birth_chart(dob: str, tob: str, city: str, name: str = "") -> str:
    """Given date, time, and place of birth, return real planetary positions using Ephem."""
    print(f"\n🌟 [TOOL CAUGHT] compute_birth_chart called for {name} in {city}")
    try:
        # 1. Get real coordinates
        location = geolocator.geocode(city)
        if not location:
            raise ValueError(f"Could not locate {city}")

        # 2. Setup the Ephemeris Observer
        observer = ephem.Observer()
        observer.lat = str(location.latitude)
        observer.lon = str(location.longitude)
        
        # Format date for Ephem (requires YYYY/MM/DD HH:MM:SS)
        clean_date = dob.replace("-", "/")
        clean_time = tob if ":" in tob else f"{tob}:00"
        observer.date = f"{clean_date} {clean_time}:00"

        # 3. Calculate Real Planetary Positions
        sun = ephem.Sun(observer)
        moon = ephem.Moon(observer)
        mars = ephem.Mars(observer)
        venus = ephem.Venus(observer)

        sun_sign = get_zodiac_sign(ephem.Ecliptic(sun).lon)
        moon_sign = get_zodiac_sign(ephem.Ecliptic(moon).lon)
        mars_sign = get_zodiac_sign(ephem.Ecliptic(mars).lon)
        venus_sign = get_zodiac_sign(ephem.Ecliptic(venus).lon)

        print("\n✅ REAL CHART MATH COMPUTED!")
        return (f"Accurate chart for {name} born in {city} on {dob} at {tob}:\n"
                f"Sun is in {sun_sign}\n"
                f"Moon is in {moon_sign}\n"
                f"Venus is in {venus_sign}\n"
                f"Mars is in {mars_sign}")

    except Exception as e:
        return f"CRITICAL ERROR IN CHART MATH: {str(e)}"


@tool(args_schema=TransitInput)
def get_daily_transits(city: str) -> str:
    """Fetch current planetary transits for today's date."""
    print(f"\n🪐 [TOOL CAUGHT] get_daily_transits called for today in {city}")
    try:
        location = geolocator.geocode(city)
        observer = ephem.Observer()
        if location:
            observer.lat, observer.lon = str(location.latitude), str(location.longitude)
        
        observer.date = ephem.now() # Get Right Now

        sun = ephem.Sun(observer)
        moon = ephem.Moon(observer)
        
        sun_transit = get_zodiac_sign(ephem.Ecliptic(sun).lon)
        moon_transit = get_zodiac_sign(ephem.Ecliptic(moon).lon)

        return (f"Current Planetary Transits for {datetime.now().strftime('%Y-%m-%d')}:\n"
                f"The Transiting Sun is currently in {sun_transit}.\n"
                f"The Transiting Moon is currently in {moon_transit}.")
    except Exception as e:
        return f"Error calculating transits: {str(e)}"

# =========================================================
# BUNDLE FOR AGENT
# =========================================================
ALL_TOOLS = [geocode_place, compute_birth_chart, get_daily_transits]