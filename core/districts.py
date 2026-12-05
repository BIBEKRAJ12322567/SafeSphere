"""Approximate geographic centroids for Punjab districts (lat, lng)."""

PUNJAB_CENTER = (31.1471, 75.3412)

DISTRICT_CENTROIDS = {
    "amritsar": (31.6340, 74.8723),
    "barnala": (30.3753, 75.5487),
    "bathinda": (30.2110, 74.9455),
    "faridkot": (30.6774, 74.7539),
    "fatehgarh_sahib": (30.6435, 76.3970),
    "fazilka": (30.4021, 74.0280),
    "ferozepur": (30.9331, 74.6225),
    "gurdaspur": (32.0419, 75.4053),
    "hoshiarpur": (31.5143, 75.9115),
    "jalandhar": (31.3260, 75.5762),
    "kapurthala": (31.3720, 75.3821),
    "ludhiana": (30.9010, 75.8573),
    "malerkotla": (30.5250, 75.8780),
    "mansa": (29.9995, 75.3937),
    "moga": (30.8230, 75.1734),
    "mohali": (30.7046, 76.7179),
    "pathankot": (32.2643, 75.6421),
    "patiala": (30.3398, 76.3869),
    "rupnagar": (30.9661, 76.5231),
    "sangrur": (30.2458, 75.8421),
    "shahid_bhagat_singh_nagar": (31.1256, 76.1186),
    "sri_muktsar_sahib": (30.4762, 74.5122),
    "tarn_taran": (31.4519, 74.9277),
}


def district_coords(district_key, fallback=PUNJAB_CENTER):
    """Return (lat, lng) for a Punjab district key or Punjab center fallback."""
    return DISTRICT_CENTROIDS.get(district_key or "", fallback)
