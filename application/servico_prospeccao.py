from adapters.osm_adapter import OSMAdapter


class ServicoProspeccao:
    def __init__(self):
        # Aqui inicializamos o robô que conecta com o mundo real
        self.robô_mapas = OSMAdapter()

    def executar_prospeccao(self, cidade_alvo: str) -> list:
        # Repassa a chamada sem mascarar!
        # O robô vai ao OSM, busca os dados e devolve exatamente o que encontrou.
        return self.robô_mapas.buscar_empresas_por_cidade(cidade_alvo, "indústria")
