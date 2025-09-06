import json, math
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
from datetime import datetime, timezone

# --- CONFIG ---
API_KEY   = "Add_Your_N2YO_API_KEY"   # <- put your key here
NORAD_ID  = 25544                  # ISS
OBS_LAT   = 43.6532                # your latitude
OBS_LON   = -79.3832               # your longitude
OBS_ALT_M = 100                    # your altitude above sea level (m)

def km_to_mi(x): return x * 0.621371

# WGS-84 Earth to ECEF (km)
def geodetic_to_ecef(lat_deg, lon_deg, alt_km):
    a = 6378.137; e2 = 6.69437999014e-3
    lat = math.radians(lat_deg); lon = math.radians(lon_deg)
    N = a / math.sqrt(1 - e2 * (math.sin(lat)**2))
    x = (N + alt_km) * math.cos(lat) * math.cos(lon)
    y = (N + alt_km) * math.cos(lat) * math.sin(lon)
    z = (N * (1 - e2) + alt_km) * math.sin(lat)
    return (x, y, z)

def vec_dist_km(p, q):
    return math.sqrt((p[0]-q[0])**2 + (p[1]-q[1])**2 + (p[2]-q[2])**2)

def deg_to_hms(deg):
    hrs = deg / 15.0
    h = int(hrs); m = int((hrs - h) * 60); s = (hrs - h - m/60) * 3600
    return f"{h:02d}h {m:02d}m {s:05.2f}s"

def deg_to_dms(deg):
    sign = "-" if deg < 0 else "+"
    d = abs(deg); dd = int(d); mm = int((d - dd) * 60); ss = (d - dd - mm/60) * 3600
    return f"{sign}{dd:02d}° {mm:02d}' {ss:05.2f}\""

def gmst_deg(dt_utc):
    # Greenwhich Mean Sidereal Time (deg)
    y, m = dt_utc.year, dt_utc.month
    d = dt_utc.day + (dt_utc.hour + (dt_utc.minute + dt_utc.second/60)/60)/24
    if m <= 2: y -= 1; m += 12
    A = y // 100; B = 2 - A + A // 5
    JD = int(365.25*(y + 4716)) + int(30.6001*(m + 1)) + d + B - 1524.5
    T = (JD - 2451545.0)/36525.0
    gmst = (280.46061837 + 360.98564736629*(JD - 2451545.0)
            + 0.000387933*T*T - (T**3)/38710000.0) % 360.0
    return gmst

def lst_hms(dt_utc, lon_deg):
    return deg_to_hms((gmst_deg(dt_utc) + lon_deg) % 360.0)

url = (f"https://api.n2yo.com/rest/v1/satellite/positions/"
       f"{NORAD_ID}/{OBS_LAT}/{OBS_LON}/{OBS_ALT_M}/2/&apiKey={API_KEY}")

try:
    with urlopen(url, timeout=15) as r:
        data = json.load(r)
except HTTPError as e:
    raise SystemExit(f"HTTP error {e.code}: {e.reason}")
except URLError as e:
    raise SystemExit(f"Network error: {e.reason}")

info = data["info"]
p0, p1 = data["positions"][0], data["positions"][1]

# Times
utc_dt   = datetime.fromtimestamp(p0["timestamp"], tz=timezone.utc)
local_dt = utc_dt.astimezone()  # your OS timezone

# Speed from consecutive ECEF positions (km/s)
r0 = geodetic_to_ecef(p0["satlatitude"], p0["satlongitude"], p0["sataltitude"])
r1 = geodetic_to_ecef(p1["satlatitude"], p1["satlongitude"], p1["sataltitude"])
speed_kms = vec_dist_km(r0, r1) / 1.0
speed_mis = km_to_mi(speed_kms)

# Output (matches the fields on the N2YO page)
print("SPACE STATION")
print(f"NORAD ID: {info['satid']}")
print(f"LOCAL TIME: {local_dt.strftime('%Y-%m-%d %H:%M:%S %Z')}")
print(f"UTC: {utc_dt.strftime('%Y-%m-%d %H:%M:%S UTC')}")
print(f"LATITUDE: {p0['satlatitude']:.5f}")
print(f"LONGITUDE: {p0['satlongitude']:.5f}")
print(f"ALTITUDE [km]: {p0['sataltitude']:.2f}")
print(f"ALTITUDE [mi]: {km_to_mi(p0['sataltitude']):.2f}")
print(f"SPEED [km/s]: {speed_kms:.2f}")
print(f"SPEED [mi/s]: {speed_mis:.2f}")
print(f"AZIMUTH: {p0['azimuth']:.2f}°")
print(f"ELEVATION: {p0['elevation']:.2f}°")
print(f"RIGHT ASCENSION: {deg_to_hms(p0['ra'])}  ({p0['ra']:.2f}°)")
print(f"DECLINATION: {deg_to_dms(p0['dec'])}  ({p0['dec']:.2f}°)")
print(f"Local Sidereal Time: {lst_hms(utc_dt, OBS_LON)}")
