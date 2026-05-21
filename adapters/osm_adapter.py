# adapters/osm_adapter.py
import requests
import time

class OSMAdapter:
    def __init__(self):
        self.base_url = "https://nominatim.openstreetmap.org/search"
        self.headers = {
            'User-Agent': 'AlvoCertov2/2.0 (contato@alvocerto.com.br)'
        }

    def buscar_empresas_por_cidade(self, cidade: str, categoria: str) -> list:
        # Limpa o nome da cidade removendo o estado se houver (Ex: CONTAGEM/MG -> CONTAGEM)
        cidade_limpa = cidade.split('/')[0].strip()
        
        params = {
            'q': f"{categoria} em {cidade_limpa}",
            'format': 'json',
            'limit': 10,  # Aumentamos para trazer mais oportunidades reais
            'addressdetails': 1
        }

        try:
            # Respeito aos servidores do OSM
            time.sleep(1)
            response = requests.get(self.base_url, params=params, headers=self.headers)
            dados = response.json()

            leads = []
            for item in dados:
                # Extraímos as coordenadas reais do mapa
                lat = item.get("lat")
                lon = item.get("lon")
                
                if lat and lon:
                    leads.append({
                        "nome": item.get("display_name").split(',')[0],
                        "segmento": categoria.capitalize(),
                        "latitude": float(lat),
                        "longitude": float(lon),
                        "detalhes": item.get("display_name")
                    })
            return leads
        except Exception as e:
            print(f"❌ Erro ao conectar com OpenStreetMap: {e}")
            return []