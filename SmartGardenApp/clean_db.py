import boto3

# CONFIGURATION
REGION = 'us-east-1'
TABLE_NAME = 'GardenData'
TARGET_DEVICE = 'SmartGarden_ESP32'

dynamodb = boto3.resource('dynamodb', region_name=REGION)
table = dynamodb.Table(TABLE_NAME)

def clean_database():
    print("DEMARRAGE DU NETTOYAGE...")
    
    # 1. On récupère tout
    response = table.scan()
    items = response['Items']
    
    count_deleted = 0
    
    for item in items:
        # On ne touche qu'à ton appareil
        if item.get('deviceId') != TARGET_DEVICE:
            continue
            
        ts = int(item.get('timestamp', 0))
        
        # LOGIQUE DE NETTOYAGE :
        # Si le timestamp est plus grand que 4 Millions, c'est une vieille donnée "Fantôme".
        # On la supprime.
        if ts > 4000000:
            print(f"Suppression de l'item fantôme : {ts}")
            table.delete_item(
                Key={
                    'deviceId': TARGET_DEVICE,
                    'timestamp': ts
                }
            )
            count_deleted += 1

    print("------------------------------------------------")
    print(f"TERMINÉ. Nombre de lignes supprimées : {count_deleted}")
    print("Ta base de données est maintenant propre.")

if __name__ == '__main__':
    clean_database()
