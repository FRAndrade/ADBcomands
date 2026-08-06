"""
adb_core.py
===========
Núcleo compartilhado do toolkit de automação Android via ADB.

Reúne as funções mais usadas nos scripts do projeto (execução de comandos
ADB, leitura da hierarquia de UI via uiautomator e localização/toque em
elementos), para evitar duplicação entre `adbToolkit.py`, `ADB_findElement.py`
e `Tc1.py`.

Pré-requisitos:
- ADB instalado e no PATH (Android SDK Platform Tools)
- Dispositivo conectado (`adb devices`)

Uso:
    from adb_core import run_adb, find_element_by_name, tap_element
"""

import subprocess
import time
import xml.etree.ElementTree as ET

MAX_WAIT_SECONDS = 2     # tempo máximo de espera por um elemento aparecer na tela
POLL_INTERVAL = 0.5      # intervalo entre tentativas de busca


# ---------------------------------------------------------------------------
# Função base: executa qualquer comando ADB e retorna a saída
# ---------------------------------------------------------------------------
def run_adb(command: list[str], device_id: str | None = None) -> str:
    """
    Executa um comando ADB.

    Args:
        command: lista com o comando e argumentos, ex: ["shell", "settings", "get", ...]
        device_id: serial do dispositivo (útil quando há mais de um conectado).
                   Se None, usa o único dispositivo conectado.

    Returns:
        Saída (stdout) do comando como string.
    """
    base_cmd = ["adb"]
    if device_id:
        base_cmd += ["-s", device_id]
    base_cmd += command

    result = subprocess.run(base_cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"[ERRO] Comando falhou: {' '.join(base_cmd)}")
        print(result.stderr.strip())

    return result.stdout.strip()


# ---------------------------------------------------------------------------
# Dispositivos
# ---------------------------------------------------------------------------
def list_devices() -> str:
    """Lista os dispositivos conectados ao ADB."""
    return run_adb(["devices", "-l"])


def get_device_model(device_id: str | None = None) -> str:
    """Retorna o modelo do dispositivo."""
    return run_adb(["shell", "getprop", "ro.product.model"], device_id)


def get_android_version(device_id: str | None = None) -> str:
    """Retorna a versão do Android instalada."""
    return run_adb(["shell", "getprop", "ro.build.version.release"], device_id)


# ---------------------------------------------------------------------------
# Captura da hierarquia de UI (uiautomator dump)
# ---------------------------------------------------------------------------
def get_ui_dump(device_id: str | None = None) -> ET.Element:
    """
    Gera o dump da hierarquia de UI atual do dispositivo e retorna
    a raiz (root) da árvore XML para ser percorrida.
    """
    remote_path = "/sdcard/window_dump.xml"
    local_path = "window_dump.xml"

    run_adb(["shell", "uiautomator", "dump", remote_path], device_id)
    run_adb(["pull", remote_path, local_path], device_id)
    run_adb(["shell", "rm", remote_path], device_id)

    tree = ET.parse(local_path)
    return tree.getroot()


def dump_screen_elements(device_id: str | None = None) -> None:
    """
    Imprime todos os textos/content-desc/resource-id visíveis na tela atual.
    Útil para descobrir os nomes corretos de menus/itens antes de automatizar.
    """
    root = get_ui_dump(device_id)
    for node in root.iter("node"):
        text = node.get("text", "")
        desc = node.get("content-desc", "")
        res_id = node.get("resource-id", "")
        if text or desc:
            print(f"text='{text}' | content-desc='{desc}' | resource-id='{res_id}'")


# ---------------------------------------------------------------------------
# Busca de elementos (com retry, útil quando a tela ainda está carregando)
# ---------------------------------------------------------------------------
def find_element_by_name(
    name: str,
    device_id: str | None = None,
    timeout: float = MAX_WAIT_SECONDS,
) -> dict | None:
    """
    Procura um elemento cujo `text` ou `content-desc` seja igual (ou contenha)
    o valor de `name`. Tenta novamente durante até `timeout` segundos.

    Returns:
        Dicionário com os atributos do elemento encontrado, ou None.
    """
    elapsed = 0.0
    while elapsed < timeout:
        root = get_ui_dump(device_id)
        for node in root.iter("node"):
            text = node.get("text", "")
            content_desc = node.get("content-desc", "")
            if name == text or name == content_desc or name in text or name in content_desc:
                print(f"[OK] Elemento encontrado por name='{name}'")
                return node.attrib

        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL

    print(f"[NAO ENCONTRADO] Nenhum elemento com name='{name}' após {timeout}s")
    return None


def find_element_by_resource_id(
    resource_id: str,
    device_id: str | None = None,
    timeout: float = MAX_WAIT_SECONDS,
) -> dict | None:
    """
    Procura um elemento cujo `resource-id` seja igual ao informado.
    Tenta novamente durante até `timeout` segundos.

    Returns:
        Dicionário com os atributos do elemento encontrado, ou None.
    """
    elapsed = 0.0
    while elapsed < timeout:
        root = get_ui_dump(device_id)
        for node in root.iter("node"):
            if node.get("resource-id", "") == resource_id:
                print(f"[OK] Elemento encontrado por resource-id='{resource_id}'")
                return node.attrib

        time.sleep(POLL_INTERVAL)
        elapsed += POLL_INTERVAL

    print(f"[NAO ENCONTRADO] Nenhum elemento com resource-id='{resource_id}' após {timeout}s")
    return None


# ---------------------------------------------------------------------------
# Utilitários de toque
# ---------------------------------------------------------------------------
def get_element_center(element: dict) -> tuple[int, int]:
    """
    O atributo 'bounds' vem no formato "[x1,y1][x2,y2]".
    Calcula o ponto central do elemento, útil para simular um toque nele.
    """
    bounds = element["bounds"]
    left_top, right_bottom = bounds.split("][")
    x1, y1 = map(int, left_top.replace("[", "").split(","))
    x2, y2 = map(int, right_bottom.replace("]", "").split(","))
    return (x1 + x2) // 2, (y1 + y2) // 2


def tap_element(element: dict, device_id: str | None = None) -> None:
    """Simula um toque no centro do elemento informado."""
    x, y = get_element_center(element)
    run_adb(["shell", "input", "tap", str(x), str(y)], device_id)
    print(f"Toque realizado em ({x}, {y})")
    time.sleep(1)  # pequena pausa para a tela reagir ao toque


def adb_swipe(
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    duration_ms: int = 300,
    device_id: str | None = None,
) -> None:
    """
    Simula um swipe (arrastar) na tela, do ponto (x1, y1) até (x2, y2).

    Args:
        x1, y1: coordenadas de início do swipe.
        x2, y2: coordenadas de fim do swipe.
        duration_ms: duração do gesto em milissegundos (quanto maior, mais lento).
        device_id: serial do dispositivo, se houver mais de um conectado.
    """
    run_adb(
        ["shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms)],
        device_id,
    )
    print(f"Swipe realizado de ({x1}, {y1}) até ({x2}, {y2})")
    time.sleep(1)  # pequena pausa para a tela reagir ao gesto
