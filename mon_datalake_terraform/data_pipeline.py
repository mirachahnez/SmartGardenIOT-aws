import boto3
import pandas as pd
from decimal import Decimal
import os

# --- CONFIGURATION ---
TABLE_NAME = 'GardenData'
BUCKET_NAME = 'projet-jardin-data-20260104203459944000000001' 
FILE_NAME = 'historique_plantes.csv'

# Le nom EXACT que tu as mis dans ton code Wokwi/ESP32
DEVICE_ID_CIBLE = "SmartGarden_ESP32" 

def extract_and_upload():
    print(f"🚀 Pipeline ETL : Extraction exclusive pour '{DEVICE_ID_CIBLE}'...")
    
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    s3_client = boto3.client('s3', region_name='us-east-1')
    table = dynamodb.Table(TABLE_NAME)

    response = table.scan()
    data = response['Items']
    while 'LastEvaluatedKey' in response:
        response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        data.extend(response['Items'])
    
    print(f"   -> Total brut en base : {len(data)} lignes.")

    processed_data = []
    
    for item in data:
        # 1. FILTRE DE SECURITÉ : On vérifie l'ID de l'appareil
        # Si ce n'est pas le bon appareil, on passe au suivant
        if item.get('deviceId') != DEVICE_ID_CIBLE:
            continue

        # 2. Vérification des données
        if 'z1_moisture' not in item or 'z2_moisture' not in item:
            continue 

        try:
            processed_data.append({
                'timestamp': float(item.get('timestamp', 0)),
                'moisture_zone1': float(item.get('z1_moisture', 0)),
                'moisture_zone2': float(item.get('z2_moisture', 0))
            })
        except Exception as e:
            pass

    print(f"   -> {len(processed_data)} lignes VALIDES conservées (Filtre DeviceId appliqué).")
    
    if len(processed_data) == 0:
        print("⚠️ Aucune donnée trouvée pour cet appareil specifique.")
        return

    # 3. Création CSV
    df = pd.DataFrame(processed_data)
    df = df.sort_values(by='timestamp')

    local_file = "/tmp/" + FILE_NAME
    df.to_csv(local_file, index=False)
    
    # Affichage de la dernière valeur pour vérification avant envoi
    last_z1 = df['moisture_zone1'].iloc[-1]
    last_z2 = df['moisture_zone2'].iloc[-1]
    
    print(f"✅ CLEAN DATA : Dernière valeur vue -> Z1: {last_z1}% | Z2: {last_z2}%")

    s3_client.upload_file(local_file, BUCKET_NAME, FILE_NAME)
    print("📤 Envoyé vers S3.")

if __name__ == "__main__":
    extract_and_upload()
