"""Données publiques : NASA POWER (soleil, température) et WorldPop (habitants)."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import requests

# Point étudié : Bobo-Dioulasso
LAT, LON = 11.18, -4.29  # Bobo-Dioulasso
CSV = Path("nasa.csv")
BRUT = Path("worldpop.tif")       # tout le Burkina (gros, pas sur GitHub)
TIF = Path("worldpop_bobo.tif")   # petite découpe autour de Bobo (sur GitHub)
URL_POP = ("https://data.worldpop.org/GIS/Population/Global_2015_2030/R2024B/2025/"
           "BFA/v1/100m/constrained/bfa_pop_2025_CN_100m_R2024B_v1.tif")
JSON = Path("nasa.json")  # fichier enregistré depuis le navigateur
RAYON_KM = 0.3  # à ajuster pour obtenir 1000 à 2000 habitants

# Récupère le soleil et la température de 2025 et les range dans nasa.csv
def telecharger_nasa():
    if JSON.exists():
        contenu = json.loads(JSON.read_text(encoding="utf-8"))
    else:
        r = requests.get("https://power.larc.nasa.gov/api/temporal/daily/point", timeout=60, params={
            "parameters": "ALLSKY_SFC_SW_DWN,T2M", "community": "RE", "latitude": LAT,
            "longitude": LON, "start": "20250101", "end": "20251231", "format": "JSON"})
        r.raise_for_status()
        contenu = r.json()
    df = pd.DataFrame(contenu["properties"]["parameter"])
    df.index = pd.to_datetime(df.index, format="%Y%m%d")
    df.replace(-999, np.nan).interpolate().to_csv(CSV, index_label="date")

# Télécharge la carte de population puis garde seulement la zone de Bobo
def telecharger_worldpop():
    """Télécharge la carte si besoin, puis découpe environ 5 km autour du point."""
    import rasterio
    from rasterio.windows import from_bounds
    if not BRUT.exists():
        print("Téléchargement WorldPop (plusieurs minutes possibles)...")
        partiel = Path("worldpop.partiel")
        with requests.get(URL_POP, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(partiel, "wb") as sortie:
                for bloc in r.iter_content(1 << 20):
                    sortie.write(bloc)
        partiel.rename(BRUT)
    with rasterio.open(BRUT) as src:
        fen = from_bounds(LON - 0.05, LAT - 0.05, LON + 0.05, LAT + 0.05, src.transform)
        fen = fen.round_offsets().round_lengths()
        a = src.read(1, window=fen)
        profil = dict(driver="GTiff", height=a.shape[0], width=a.shape[1], count=1,
                      dtype=a.dtype, crs=src.crs, nodata=src.nodata,
                      transform=src.window_transform(fen), compress="deflate")
    with rasterio.open(TIF, "w", **profil) as dst:
        dst.write(a, 1)

# Donne le soleil et la température du jour demandé
def meteo(date):
    """Renvoie (rayonnement kWh/m2/jour, température °C, donnée réelle ?)."""
    if CSV.exists():
        df = pd.read_csv(CSV, index_col="date", parse_dates=True)
        j = df.loc[pd.Timestamp(date)]
        return float(j.ALLSKY_SFC_SW_DWN), float(j.T2M), True
    return 5.5, 28.0, False  # valeurs de secours (hypothèse)

# Production = puissance des panneaux x soleil x rendement
def solaire_kwh(rayonnement, kwc=4.5, rendement=0.75):
    return kwc * rayonnement * rendement

# Additionne les habitants dans un cercle autour du point (zone témoin)
def population(rayon_km=RAYON_KM, lat=LAT, lon=LON):
    """Renvoie (habitants autour du point, donnée réelle ?)."""
    if not TIF.exists():
        return 1500, False  # valeur de secours (hypothèse)
    import rasterio
    from rasterio.windows import from_bounds
    d = rayon_km / 111  # km -> degrés
    with rasterio.open(TIF) as src:
        fen = from_bounds(lon - d, lat - d, lon + d, lat + d, src.transform)
        fen = fen.round_offsets().round_lengths()
        a = src.read(1, window=fen, masked=True)
        t = src.window_transform(fen)
    lig, col = np.indices(a.shape)
    x = t.c + (col + 0.5) * t.a
    y = t.f + (lig + 0.5) * t.e
    cercle = (x - lon) ** 2 + (y - lat) ** 2 <= d ** 2
    return int(np.ma.sum(np.ma.masked_where(~cercle, a))), True

if __name__ == "__main__":
    telecharger_nasa()
    print("Météo :", meteo("2025-03-15"))
    telecharger_worldpop()
    print("Population :", population())