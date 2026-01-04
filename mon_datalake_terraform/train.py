import boto3
import pandas as pd
from sklearn.linear_model import LinearRegression
import os

BUCKET_NAME = 'projet-jardin-data-20260104203459944000000001'
FILE_NAME = 'historique_plantes.csv'
LOCAL_FILE = '/tmp/data_downloaded.csv'

def analyser_zone(df, nom_colonne):
    """Fonction qui analyse une colonne spécifique"""
    if len(df) < 2: return "Données insuffisantes", 0

    df['temps'] = range(len(df))
    X = df[['temps']]
    y = df[nom_colonne]

    model = LinearRegression()
    model.fit(X, y)
    
    actuel = df[nom_colonne].iloc[-1]
    pente = model.coef_[0]
    
    etat = "🟢 OK"
    if actuel < 30: etat = "🔴 SEC"
    elif pente < -2 and actuel < 50: etat = "⚠️ CHUTE"
    elif actuel > 80: etat = "🔵 TROP D'EAU"
    
    return etat, actuel

def predire_secheresse():
    print("🧠 Analyse multi-zones en cours...")
    
    s3 = boto3.client('s3', region_name='us-east-1')
    try:
        s3.download_file(BUCKET_NAME, FILE_NAME, LOCAL_FILE)
    except Exception as e:
        return f"Erreur S3"

    df = pd.read_csv(LOCAL_FILE)
    
    # Analyse Zone 1
    etat1, val1 = analyser_zone(df, 'moisture_zone1')
    # Analyse Zone 2
    etat2, val2 = analyser_zone(df, 'moisture_zone2')

    # Construction du message final pour le site web
    message = f"Z1: {etat1} ({int(val1)}%) | Z2: {etat2} ({int(val2)}%)"
    
    # Priorité à l'alerte : Si l'une des deux est rouge, on alerte fort
    if "🔴" in message:
        return f"🚨 ALERTE SÉCHERESSE ! {message}"
    
    return message

if __name__ == "__main__":
    print(predire_secheresse())

