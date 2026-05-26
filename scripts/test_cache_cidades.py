import sys
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from adapters.cache_cidades_repository import CacheCidadesRepository


def main():
    cache = CacheCidadesRepository()

    cache.salvar_geocoding(
        cidade="Guarulhos",
        uf="SP",
        pais="Brasil",
        resultado={
            "lat": -23.4543,
            "lon": -46.5337,
            "display_name": "Guarulhos, Região Metropolitana de São Paulo, SP, Brasil",
        },
    )

    resultado = cache.obter_geocoding(
        cidade="guarulhos",
        uf="sp",
        pais="brasil",
    )

    print(resultado)


if __name__ == "__main__":
    main()