"""Abre o app num navegador sem janela e salva os prints em docs/img/.

Preparação (uma vez):
    pip install -r requirements-dev.txt
    playwright install chromium

Uso: python scripts/capturar_telas.py
"""

import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / "docs" / "img"
ENDERECO = "http://localhost:8599"

# nome do arquivo: (aba, altura da janela)
TELAS = {
    "categorias": ("Categorias", 900),
    "altas-e-quedas": ("Altas e quedas", 1320),
    "evolucao": ("Evolução", 900),
    "fora-da-curva": ("Fora da curva", 780),
}


def esperar_servidor():
    for _ in range(60):
        try:
            urllib.request.urlopen(f"{ENDERECO}/_stcore/health")
            return
        except OSError:
            time.sleep(0.5)
    raise RuntimeError("O Streamlit não respondeu.")


def fotografar():
    with sync_playwright() as playwright:
        navegador = playwright.chromium.launch()
        pagina = navegador.new_page(viewport={"width": 1400, "height": 900})
        pagina.goto(ENDERECO)
        pagina.locator("input[type=file]").set_input_files(
            str(RAIZ / "data" / "exemplo_precos.csv")
        )
        pagina.get_by_role("button", name="Importar arquivo").click()
        pagina.get_by_text("Arquivo importado").wait_for()

        for arquivo, (aba, altura) in TELAS.items():
            pagina.set_viewport_size({"width": 1400, "height": altura})
            pagina.get_by_role("tab", name=aba).click()
            time.sleep(3)  # espera os gráficos terminarem de desenhar
            pagina.screenshot(path=str(DESTINO / f"{arquivo}.png"))
            print(f"docs/img/{arquivo}.png")

        navegador.close()


def main():
    DESTINO.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as pasta:
        # Banco temporário, para os prints não misturarem com os seus dados.
        ambiente = {**os.environ, "MONITOR_PRECOS_DB": str(Path(pasta) / "prints.db")}
        servidor = subprocess.Popen(
            [
                sys.executable, "-m", "streamlit", "run", "app.py",
                "--server.headless", "true",
                "--server.port", "8599",
                "--client.toolbarMode", "viewer",
            ],
            cwd=RAIZ,
            env=ambiente,
            stdout=subprocess.DEVNULL,
        )
        try:
            esperar_servidor()
            fotografar()
        finally:
            servidor.terminate()
            servidor.wait()


if __name__ == "__main__":
    main()
