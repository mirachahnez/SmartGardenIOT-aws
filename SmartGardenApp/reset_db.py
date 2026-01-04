import boto3
import time

# CONFIGURATION
REGION = 'us-east-1'
TABLE_NAME = 'GardenData'
TARGET_DEVICE = 'SmartGarden_ESP32'

dynamodb = boto3.resource('dynamodb', region_name=REGION)
table = dynamodb.Table(TABLE_NAME)

def wipe_device_data():
    print(f"⚠️  ATTENTION : Suppression TOTALE des données pour {TARGET_DEVICE}...")
    
    # On récupère tout
    response = table.scan()
    items = response['Items']
    
    deleted_count = 0
    
    with table.batch_writer() as batch:
        for item in items:
            if item.get('deviceId') == TARGET_DEVICE:
                ts = int(item['timestamp'])
                # On supprime TOUT, sans regarder la valeur du timestamp
                batch.delete_item(
                    Key={
                        'deviceId': TARGET_DEVICE,
                        'timestamp': ts
                    }
                )
                deleted_count += 1
                print(f" -> Supprimé : timestamp {ts}")

    print("------------------------------------------------")
    print(f"✅ TERMINÉ. {deleted_count} lignes supprimées.")
    print("La base est VIDE pour cet appareil. Tu peux recommencer proprement.")

if __name__ == '__main__':
    wipe_device_data()
