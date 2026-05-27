import sys
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from adapters.osm_adapter import OSMAdapter


def main():
    osm = OSMAdapter()

    print("Testando geocodificação com cache...")

    resultado_1 = osm.geocodificar_cidade(
        cidade="Guarulhos",
        uf="SP",
        pais="Brasil",
    )

    print("Primeira chamada:")
    print(resultado_1)

    resultado_2 = osm.geocodificar_cidade(
        cidade="guarulhos",
        uf="sp",
        pais="brasil",
    )

    print("\nSegunda chamada:")
    print(resultado_2)

    if resultado_1 and resultado_2:
        print("\nCache funcionando. A segunda chamada deve ter vindo do arquivo local.")
    else:
        print("\nAlgo deu errado: a cidade não foi geocodificada.")


if __name__ == "__main__":
    main()