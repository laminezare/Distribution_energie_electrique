"""
Données publiques du projet (partie de Fatim).

- NASA POWER : rayonnement solaire et température de chaque jour de 2025.
- WorldPop   : nombre estimé d'habitants par carré d'environ 100 m.

Lancer "python donnees.py" une fois : le programme crée nasa.csv et
worldpop_bobo.tif, que l'application lit ensuite.
"""
import json                  # lire un fichier au format JSON
from pathlib import Path     # manipuler les noms de fichiers
import numpy as np           # calculs sur des grilles de nombres
import pandas as pd          # tableaux de données
import requests              # télécharger depuis Internet

LAT, LON = 11.18, -4.29  # Bobo-Dioulasso (latitude, longitude)
CSV = Path("nasa.csv")   # soleil et température, prêts à l'emploi
BRUT = Path("worldpop.tif")       # tout le Burkina (gros, pas sur GitHub)
TIF = Path("worldpop_bobo.tif")   # petite découpe autour de Bobo (sur GitHub)
URL_POP = ("https://data.worldpop.org/GIS/Population/Global_2015_2030/R2024B/2025/"
           "BFA/v1/100m/constrained/bfa_pop_2025_CN_100m_R2024B_v1.tif")
JSON = Path("nasa.json")  # secours : fichier NASA enregistré depuis le navigateur
RAYON_KM = 0.3  # rayon de la zone étudiée ; plus petit = moins d'habitants

def telecharger_nasa():
    """Récupère la météo de 2025 et l'enregistre dans nasa.csv."""
    if JSON.exists():
        # Solution de secours : on lit le fichier déjà enregistré
        contenu = json.loads(JSON.read_text(encoding="utf-8"))
    else:
        # ALLSKY_SFC_SW_DWN = rayonnement solaire, T2M = température à 2 m
        r = requests.get("https://power.larc.nasa.gov/api/temporal/daily/point", timeout=60, params={
            "parameters": "ALLSKY_SFC_SW_DWN,T2M", "community": "RE", "latitude": LAT,
            "longitude": LON, "start": "20250101", "end": "20251231", "format": "JSON"})
        r.raise_for_status()  # arrête le programme si le site répond par une erreur
        contenu = r.json()
    df = pd.DataFrame(contenu["properties"]["parameter"])  # une ligne par jour
    df.index = pd.to_datetime(df.index, format="%Y%m%d")   # texte -> date
    # La NASA note -999 une mesure absente : on la remplace par une valeur
    # intermédiaire entre les jours voisins
    df.replace(-999, np.nan).interpolate().to_csv(CSV, index_label="date")

def telecharger_worldpop():
    """Télécharge la carte si besoin, puis découpe environ 5 km autour du point."""
    import rasterio                          # lecture des cartes GeoTIFF
    from rasterio.windows import from_bounds
    if not BRUT.exists():
        print("Téléchargement WorldPop (plusieurs minutes possibles)...")
        # Nom provisoire : un téléchargement coupé ne passe pas pour complet
        partiel = Path("worldpop.partiel")
        with requests.get(URL_POP, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(partiel, "wb") as sortie:
                for bloc in r.iter_content(1 << 20):  # blocs de 1 Mo
                    sortie.write(bloc)
        partiel.rename(BRUT)
    with rasterio.open(BRUT) as src:
        # Fenêtre de 0,05 degré (environ 5 km) de chaque côté du point
        fen = from_bounds(LON - 0.05, LAT - 0.05, LON + 0.05, LAT + 0.05, src.transform)
        fen = fen.round_offsets().round_lengths()  # nombres entiers de pixels
        a = src.read(1, window=fen)                # habitants par pixel
        # Description de la petite carte (taille, type, position sur la Terre)
        profil = dict(driver="GTiff", height=a.shape[0], width=a.shape[1], count=1,
                      dtype=a.dtype, crs=src.crs, nodata=src.nodata,
                      transform=src.window_transform(fen), compress="deflate")
    with rasterio.open(TIF, "w", **profil) as dst:
        dst.write(a, 1)

def meteo(date):
    """Renvoie (rayonnement kWh/m2/jour, température °C, donnée réelle ?)."""
    if CSV.exists():
        df = pd.read_csv(CSV, index_col="date", parse_dates=True)
        j = df.loc[pd.Timestamp(date)]  # la ligne du jour demandé
        return float(j.ALLSKY_SFC_SW_DWN), float(j.T2M), True
    return 5.5, 28.0, False  # valeurs de secours (hypothèse)

def solaire_kwh(rayonnement, kwc=4.5, rendement=0.75):
    """Production journalière : puissance installée x soleil x rendement.

    La puissance (4,5 kWc) et le rendement (0,75) sont des hypothèses.
    """
    return kwc * rayonnement * rendement

def population(rayon_km=RAYON_KM, lat=LAT, lon=LON):
    """Renvoie (habitants autour du point, donnée réelle ?)."""
    if not TIF.exists():
        return 1500, False  # valeur de secours (hypothèse)
    import rasterio
    from rasterio.windows import from_bounds
    d = rayon_km / 111  # km -> degrés (1 degré vaut environ 111 km)
    with rasterio.open(TIF) as src:
        # On ne lit que le carré qui entoure le cercle
        fen = from_bounds(lon - d, lat - d, lon + d, lat + d, src.transform)
        fen = fen.round_offsets().round_lengths()
        a = src.read(1, window=fen, masked=True)  # pixels sans donnée ignorés
        t = src.window_transform(fen)
    lig, col = np.indices(a.shape)     # numéro de ligne et de colonne des pixels
    x = t.c + (col + 0.5) * t.a        # longitude du centre de chaque pixel
    y = t.f + (lig + 0.5) * t.e        # latitude du centre de chaque pixel
    cercle = (x - lon) ** 2 + (y - lat) ** 2 <= d ** 2  # pixels dans le cercle
    # On additionne les habitants des pixels situés dans le cercle
    return int(np.ma.sum(np.ma.masked_where(~cercle, a))), True

# Exécuté seulement avec "python donnees.py", pas lors d'un import
if __name__ == "__main__":
    telecharger_nasa()
    print("Météo :", meteo("2025-03-15"))
    telecharger_worldpop()
    print("Population :", population())