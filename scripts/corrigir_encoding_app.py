from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
CAMINHO_APP = RAIZ_PROJETO / "app.py"


def tentar_corrigir_mojibake(texto: str) -> str:
    marcadores = ("Ã", "Â", "ðŸ")

    if not any(marcador in texto for marcador in marcadores):
        return texto

    try:
        return texto.encode("latin1").decode("utf-8")
    except UnicodeError:
        return texto


def main() -> None:
    conteudo_bytes = CAMINHO_APP.read_bytes()

    if conteudo_bytes.startswith(b"\xef\xbb\xbf"):
        conteudo_bytes = conteudo_bytes[3:]

    try:
        texto = conteudo_bytes.decode("utf-8")
    except UnicodeDecodeError:
        texto = conteudo_bytes.decode("cp1252")

    texto = texto.replace("\r\n", "\n")
    texto = tentar_corrigir_mojibake(texto)

    CAMINHO_APP.write_text(texto, encoding="utf-8", newline="\n")

    print("app.py salvo em UTF-8 sem BOM e com quebras LF.")


if __name__ == "__main__":
    main()
