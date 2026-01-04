from flask import Flask, render_template
import boto3
import pandas as pd
from sklearn.linear_model import LinearRegression
from datetime import datetime
import os

app = Flask(__name__)

# --- CONFIGURATION ---
# Mets ici le nom EXACT de ta table DynamoDB
TABLE_NAME = 'GardenData'
# L'ID que tu as mis dans ton code Wokwi
DEVICE_ID_CIBLE = "SmartGarden_ESP32"

# Connexion AWS (assure-toi que tes crédentials sont configurés sur l'EC2)
dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
table = dynamodb.Table(TABLE_NAME)

def get_smart_data():
    """ Récupère, nettoie et analyse les données avec IA """
    try:
        # 1. Lecture DynamoDB
        response = table.scan()
        data = response['Items']
        while 'LastEvaluatedKey' in response:
            response = table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
            data.extend(response['Items'])

        # 2. Nettoyage & Filtrage
        clean_rows = []
        for item in data:
            if item.get('deviceId') != DEVICE_ID_CIBLE: continue
            if 'z1_moisture' not in item: continue
            
            # Conversion timestamp en heure lisible pour le graphique
            ts = float(item['timestamp'])
            heure_fmt = datetime.fromtimestamp(ts).strftime('%H:%M:%S')

            clean_rows.append({
                'timestamp': ts,
                'z1': float(item['z1_moisture']),
                'z2': float(item['z2_moisture']),
                'date': heure_fmt
            })

        if not clean_rows:
            return None, None

        # Conversion en DataFrame et Tri
        df = pd.DataFrame(clean_rows)
        df = df.sort_values(by='timestamp')

        # On garde les 20 dernières mesures pour le graphique (plus intéressant)
        df_recent = df.tail(20).copy()

        # 3. ANALYSE MACHINE LEARNING (Sur les données récentes)
        analyse_resultat = {}
        
        for zone in ['z1', 'z2']:
            y = df_recent[zone]
            X = pd.DataFrame({'temps': range(len(df_recent))})
            
            model = LinearRegression()
            model.fit(X, y)
            
            valeur_actuelle = int(y.iloc[-1])
            pente = model.coef_[0]

            # Logique de décision et Couleurs Vives
            # On utilise des noms de classe CSS personnalisés
            etat = "neon-green"
            msg = "Plante heureuse 🌿"
            emoji = "🟢"
            
            if valeur_actuelle < 30:
                etat = "neon-red"
                msg = "🚨 SÉCHERESSE CRITIQUE"
                emoji = "🔥"
            elif valeur_actuelle > 80:
                etat = "neon-blue"
                msg = "💧 Sol saturé d'eau"
                emoji = "🌊"
            elif pente < -5 and valeur_actuelle < 60:
                etat = "neon-orange"
                msg = "📉 Chute rapide détectée"
                emoji = "⚠️"

            analyse_resultat[zone] = {
                "valeur": valeur_actuelle,
                "msg": msg,
                "color_class": etat,
                "emoji": emoji,
                "pente": round(pente, 2)
            }

        # Important : pour le graphique JS, on envoie les listes pures
        chart_data = {
            'labels': df_recent['date'].tolist(),
            'z1': df_recent['z1'].tolist(),
            'z2': df_recent['z2'].tolist()
        }

        # On retourne: les données pour le graph, l'analyse ML, et l'historique complet pour le tableau
        return chart_data, analyse_resultat, df_recent.sort_values(by='timestamp', ascending=False).to_dict('records')

    except Exception as e:
        print(f"Erreur Backend : {e}")
        return None, None, None

@app.route('/')
def index():
    # On récupère les 3 packs de données
    chart_data, intelligence, history = get_smart_data()
    return render_template('index.html', chart=chart_data, ml=intelligence, data=history)

if __name__ == '__main__':
    # Port 5000 ouvert sur le web
    app.run(host='0.0.0.0', port=5000, debug=True)
