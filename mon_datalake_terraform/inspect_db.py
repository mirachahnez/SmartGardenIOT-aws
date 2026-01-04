import boto3
import json
from decimal import Decimal

# Cette petite classe sert juste à afficher les nombres "Decimal" de DynamoDB sans planter
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

def inspecter_dynamodb():
    print("🔍 Connexion à DynamoDB (Table: GardenData)...")
    
    dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
    table = dynamodb.Table('GardenData')

    try:
        # On lit TOUTE la table
        response = table.scan()
        items = response['Items']
        
        print(f"📊 Nombre total d'éléments trouvés : {len(items)}")
        print("-" * 40)

        # On affiche les 5 derniers éléments (les plus récents en théorie)
        # Si tu veux tout voir, enlève le [-5:]
        derniers_items = items[-5:] if len(items) > 5 else items

        for i, item in enumerate(derniers_items):
            print(f"\nItem #{i+1} :")
            # On affiche en joli JSON
            print(json.dumps(item, cls=DecimalEncoder, indent=4))
            print("-" * 20)
            
    except Exception as e:
        print(f"❌ Erreur : {e}")

if __name__ == "__main__":
    inspecter_dynamodb()
