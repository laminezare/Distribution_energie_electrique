"""
Prévision de la demande par zone (partie de Fatim).

Attention : la consommation d'apprentissage est SIMULÉE, faute de mesures.
Le modèle montre la méthode, il ne décrit pas la consommation réelle.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

# Hypothèses : part des habitants ayant l'électricité ; kWh/personne/jour
ACCES, KWH_HAB = 0.34, 0.1

def simuler():
    """3 années fictives. On prédit un coefficient : demande / demande de base.

    1 = demande normale ; 1,2 = 20 % de plus ; 0,6 = 40 % de moins.
    """
    rng = np.random.default_rng(42)  # graine fixe : mêmes résultats partout
    d = pd.date_range("2022-01-01", "2024-12-31")
    # X : les informations données au modèle
    X = pd.DataFrame({"mois": d.month, "jour": d.dayofweek})  # 0 = lundi
    # Température fictive : cycle annuel + petit hasard
    X["temp"] = 28 + 4 * np.sin(2 * np.pi * (d.dayofyear - 30) / 365) + rng.normal(0, 1, len(d))
    bruit = lambda: rng.normal(0, 0.04, len(d))  # variations imprévisibles
    # Y : les réponses que le modèle doit apprendre
    Y = pd.DataFrame({
        "Z1": 1 + 0.03 * (X.temp - 28) + 0.1 * (X.jour >= 5) + bruit(),  # maisons : chaleur, week-end
        "Z2": 1 + 0.01 * (X.temp - 28) + bruit(),                         # santé : assez stable
        "Z3": np.where((X.mois >= 11) | (X.mois <= 5), 1.2, 0.6) + bruit()})  # champ : irrigation en saison sèche
    return X, Y

X, Y = simuler()
coupe = 730  # 2 ans pour apprendre, la 3e année pour tester
# Forêt aléatoire : moyenne de 100 arbres de décision
modele = RandomForestRegressor(n_estimators=100, min_samples_leaf=5, random_state=42)
modele.fit(X[:coupe], Y[:coupe])  # apprentissage

def erreurs():
    """Renvoie (erreur du modèle, erreur d'une simple moyenne).

    Erreur absolue moyenne sur l'année de test : plus petite = mieux.
    """
    moyenne = np.tile(Y[:coupe].mean().values, (len(Y) - coupe, 1))  # référence
    return (mean_absolute_error(Y[coupe:], modele.predict(X[coupe:])),
            mean_absolute_error(Y[coupe:], moyenne))

def predire(date, temp, habitants):
    """Renvoie la demande prévue en kWh/jour : {"Z1": ..., "Z2": ..., "Z3": ...}."""
    d = pd.Timestamp(date)
    # Coefficient prévu pour chacune des trois zones
    c = modele.predict(pd.DataFrame([{"mois": d.month, "jour": d.dayofweek, "temp": temp}]))[0]
    # Demande de base : maisons (selon la population), santé, champ
    base = [habitants * ACCES * KWH_HAB, 30, 40]
    return {z: round(float(b * k), 1) for z, b, k in zip(["Z1", "Z2", "Z3"], base, c)}

# Essai rapide avec "python prevision.py"
if __name__ == "__main__":
    print(predire("2025-03-15", 31, 1500))
    print("Erreur modèle / moyenne :", erreurs())