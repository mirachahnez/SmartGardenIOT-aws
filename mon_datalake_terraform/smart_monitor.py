import boto3
import pandas as pd
from sklearn.linear_model import LinearRegression
import time
import os

# --- CONFIGURATION ---
TABLE_NAME = 'GardenData'
# Ton bucket (vérifie que c'est le bon)
BUCKET_NAME = 'projet-jardin-data-20260104203459944000000001' 
FILE_NAME = 'historique_plantes.csv'
LOCAL_FILE = '/tmp/' + FILE_NAME
DEVICE_ID_CIBLE = "SmartGarden_ESP32"

# Initialisation des clients AWS
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
s3_client = boto3.client('s3', region_name='us-east-1')
table = dynamodb.Table(TABLE_NAME)

def etape_1_recuperer_donnees():
    """Récupère les données de DynamoDB, nettoie et sauvegarde en CSV"""
    try:
        response = table.scan()
        data = response['Items']
        while 'LastEvaluatedKey' in response:
            response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
            data.extend(response['Items'])

        processed_data = []
        for item in data:
            # Filtre Appareil
            if item.get('deviceId') != DEVICE_ID_CIBLE:
                continue
            
            # Filtre Format
            if 'z1_moisture' not in item:
                continue

            processed_data.append({
                'timestamp': float(item.get('timestamp', 0)),
                'moisture_zone1': float(item.get('z1_moisture', 0)),
                'moisture_zone2': float(item.get('z2_moisture', 0))
            })

        if not processed_data:
            return False

        df = pd.DataFrame(processed_data)
        df = df.sort_values(by='timestamp')
        df.to_csv(LOCAL_FILE, index=False)
        return True

    except Exception as e:
        print(f"Erreur ETL: {e}")
        return False

def etape_2_analyse_ml():
    """Lit le CSV et fait la prédiction"""
    try:
        df = pd.read_csv(LOCAL_FILE)
        if len(df) < 2: return "Données insuffisantes..."

        # Analyse
        message_final = ""
        alerte_generale = False

        # On analyse les 2 zones
        for zone in ['moisture_zone1', 'moisture_zone2']:
            
            # Préparation ML
            df['temps'] = range(len(df))
            X = df[['temps']]
            y = df[zone]
            
            model = LinearRegression()
            model.fit(X, y)
            
            actuel = int(df[zone].iloc[-1])
            pente = model.coef_[0]
            nom_zone = "Z1" if "zone1" in zone else "Z2"

            # Logique de décision
            etat = "🟢"
            if actuel < 30: 
                etat = "🔴 SEC"
                alerte_generale = True
            elif pente < -2 and actuel < 50:
                etat = "⚠️ CHUTE RAPIDE"
            elif actuel > 80:
                etat = "🔵 TROP D'EAU"
            
            message_final += f"[{nom_zone}: {actuel}% {etat}]  "

        if alerte_generale:
            return f"🚨 ALERTE : {message_final}"
        else:
            return f"✅ OK : {message_final}"

    except Exception as e:
        return f"Erreur ML: {e}"

# --- BOUCLE PRINCIPALE (Le Cœur du programme) ---
def demarrer_surveillance():
    print(f"📡 Démarrage de la surveillance pour {DEVICE_ID_CIBLE}...")
    print("Appuie sur CTRL+C pour arrêter.")
    print("-" * 50)

    while True:
        # 1. Mise à jour des données
        succes = etape_1_recuperer_donnees()
        
        if succes:
            # 2. Analyse Intelligence Artificielle
            resultat = etape_2_analyse_ml()
            
            # 3. Affichage avec l'heure
            heure = time.strftime("%H:%M:%S")
            print(f"⏰ {heure} | {resultat}")
            
            # (Optionnel) Ici, on pourrait envoyer un SMS ou activer un arrosage
            if "🚨" in resultat:
                print("   >>> 💦 ACTION REQUISE : Arrosage automatique déclenché (Simulation)")

        else:
            print("⏳ En attente de données...")

        # 4. Pause de 10 secondes avant la prochaine analyse
        time.sleep(10)

if __name__ == "__main__":
    demarrer_surveillance()
