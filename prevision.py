"""Prévision de la demande : 7 arrondissements + aéroport (consommation SIMULÉE)."""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

ACCES, KWH_HAB = 0.34, 0.1   # part ayant l'électricité ; kWh/personne/jour (hypothèses)

# Population réelle par arrondissement (monographie INSD, RGPH 2019)
POIDS = {"Z1": 70165, "Z2": 191254, "Z3": 122536, "Z4": 177049,
         "Z5": 152296, "Z6": 89836, "Z7": 181467}
# Même total qu'avant (7 x 400 habitants), réparti selon la part réelle de chaque arrondissement
TOTAL_HABITANTS = 7 * 400

# Fabrique 3 ans de consommation : chaleur et week-end augmentent la demande
def simuler():
    """3 années fictives : coefficient = demande / demande de base."""
    rng = np.random.default_rng(42)
    d = pd.date_range("2022-01-01", "2024-12-31")
    X = pd.DataFrame({"mois": d.month, "jour": d.day_of_week})
    X["temp"] = 28 + 4 * np.sin(2 * np.pi * (d.day_of_year - 30) / 365) + rng.normal(0, 1, len(d))
    y = 1 + 0.03 * (X.temp - 28) + 0.1 * (X.jour >= 5) + rng.normal(0, 0.04, len(d))
    return X, y

# Données d'apprentissage
X, y = simuler()
COUPE = 730                  # 2 ans pour apprendre, la 3e pour tester
modele = RandomForestRegressor(n_estimators=100, min_samples_leaf=5, random_state=42)
# Le modèle apprend sur les 2 premières années
modele.fit(X[:COUPE], y[:COUPE])

# Compare le modèle à une moyenne sur la 3e année
def erreurs():
    """(erreur du modèle, erreur d'une simple moyenne)."""
    moyenne = np.full(len(y) - COUPE, y[:COUPE].mean())
    return (mean_absolute_error(y[COUPE:], modele.predict(X[COUPE:])),
            mean_absolute_error(y[COUPE:], moyenne))

# Demande = habitants (part réelle) x accès x kWh/personne x coefficient prévu
def predire(date, temp):
    """Demande prévue (kWh/jour) par zone."""
    d = pd.Timestamp(date)
    k = modele.predict(pd.DataFrame([{"mois": d.month, "jour": d.day_of_week, "temp": temp}]))[0]
    total = sum(POIDS.values())
    demande = {z: round(float(TOTAL_HABITANTS * p / total * ACCES * KWH_HAB * k), 1)
               for z, p in POIDS.items()}
    # Aéroport : on prend la plus grosse demande des arrondissements
    demande["Z8"] = max(demande.values())
    return demande

if __name__ == "__main__":
    print(predire("2025-03-15", 31))
    print("Erreur modèle / moyenne :", erreurs())