"""
adb_find_element.py
====================
Funcoes para localizar elementos na tela de um dispositivo Android via ADB,
usando o UI Automator (uiautomator dump) para capturar a hierarquia de
elementos visiveis e buscar por:

    1) "name"        -> compara com o atributo `text` ou `content-desc` do elemento
    2) "resource-id"  -> compara com o atributo `resource-id` do elemento

Pre-requisitos:
- ADB instalado e no PATH
- Dispositivo conectado (adb devices)

Uso:
    python adb_find_element.py
"""

import subprocess
import xml.etree.ElementTree as ET


# ---------------------------------------------------------------------------
# Funcao base: executa comando ADB
# ---------------------------------------------------------------------------
def run_adb(command: list[str], device_id: str | None = None) -> str:
    """Executa um comando ADB e retorna o stdout."""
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
# Captura da hierarquia de UI (uiautomator dump)
# ---------------------------------------------------------------------------
def get_ui_dump(device_id: str | None = None) -> ET.Element:
    """
    Gera o dump da hierarquia de UI atual do dispositivo e retorna
    a raiz (root) da arvore XML para ser percorrida.
    """
    remote_path = "/sdcard/window_dump.xml"
    local_path = "window_dump.xml"

    run_adb(["shell", "uiautomator", "dump", remote_path], device_id)
    run_adb(["pull", remote_path, local_path], device_id)
    run_adb(["shell", "rm", remote_path], device_id)

    tree = ET.parse(local_path)
    return tree.getroot()


# ---------------------------------------------------------------------------
# Busca por "name" (text ou content-desc)
# ---------------------------------------------------------------------------
def find_element_by_name(name: str, device_id: str | None = None) -> dict | None:
    """
    Procura um elemento na tela cujo atributo `text` ou `content-desc`
    seja igual (ou contenha) o valor de `name`.

    Returns:
        Um dicionario com os atributos do elemento encontrado, ou None
        se nao for encontrado.
    """
    root = get_ui_dump(device_id)

    for node in root.iter("node"):
        text = node.get("text", "")
        content_desc = node.get("content-desc", "")

        if name == text or name == content_desc or name in text or name in content_desc:
            print(f"[OK] Elemento encontrado por name='{name}'")
            return node.attrib

    print(f"[NAO ENCONTRADO] Nenhum elemento com name='{name}'")
    return None


# ---------------------------------------------------------------------------
# Busca por "resource-id"
# ---------------------------------------------------------------------------
def find_element_by_resource_id(resource_id: str, device_id: str | None = None) -> dict | None:
    """
    Procura um elemento na tela cujo atributo `resource-id` seja igual
    ao valor informado.

    Exemplo de resource_id: "com.android.settings:id/switch_widget"

    Returns:
        Um dicionario com os atributos do elemento encontrado, ou None
        se nao for encontrado.
    """
    root = get_ui_dump(device_id)

    for node in root.iter("node"):
        if node.get("resource-id", "") == resource_id:
            print(f"[OK] Elemento encontrado por resource-id='{resource_id}'")
            return node.attrib

    print(f"[NAO ENCONTRADO] Nenhum elemento com resource-id='{resource_id}'")
    return None


# ---------------------------------------------------------------------------
# Utilitario: extrai o centro do elemento a partir do atributo "bounds"
# ---------------------------------------------------------------------------
def get_element_center(element: dict) -> tuple[int, int]:
    """
    O atributo 'bounds' vem no formato "[x1,y1][x2,y2]".
    Essa funcao calcula o ponto central do elemento, util para
    depois simular um toque (tap) nele.
    """
    bounds = element["bounds"]
    left_top, right_bottom = bounds.split("][")
    x1, y1 = map(int, left_top.replace("[", "").split(","))
    x2, y2 = map(int, right_bottom.replace("]", "").split(","))

    center_x = (x1 + x2) // 2
    center_y = (y1 + y2) // 2
    return center_x, center_y


# ---------------------------------------------------------------------------
# Utilitario: toca no elemento encontrado
# ---------------------------------------------------------------------------
def tap_element(element: dict, device_id: str | None = None) -> None:
    """Simula um toque no centro do elemento informado."""
    x, y = get_element_center(element)
    run_adb(["shell", "input", "tap", str(x), str(y)], device_id)
    print(f"Toque realizado em ({x}, {y})")


# ---------------------------------------------------------------------------
# Exemplo de uso
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Exemplo: buscar um item pelo nome (texto visivel na tela)
    item = find_element_by_name("30 minutos")
    if item:
        print(item)
        tap_element(item)

    ## Exemplo: buscar um item pelo resource-id
    #item = find_element_by_resource_id("com.android.settings:id/switch_widget")
    #if item:
    #    print(item)