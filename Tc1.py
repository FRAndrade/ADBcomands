"""
adb_set_screen_timeout.py
==========================
Fluxo completo via ADB para:
    1) Fechar todos os apps de terceiros em execucao
    2) Abrir o app de Configuracoes
    3) Navegar ate a tela de "Tela" / "Brilho"
    4) Encontrar o item de "Apagamento automatico da tela" (screen timeout)
    5) Selecionar a opcao de 5 minutos

IMPORTANTE:
Os textos dos menus (ex: "Tela", "Apagamento automatico da tela", "5 minutos")
variam de acordo com o fabricante (Samsung, Motorola, Xiaomi, AOSP puro) e o
idioma do sistema. Ajuste as constantes no topo do script conforme a UI do
seu dispositivo de teste. Voce pode descobrir os textos exatos rodando
`dump_screen_elements()` a qualquer momento durante a navegacao manual.

Pre-requisitos:
- ADB instalado e no PATH
- Dispositivo conectado (adb devices)
- Depuracao USB ativada

Uso:
    python adb_set_screen_timeout.py
"""

import subprocess
import time
import xml.etree.ElementTree as ET


# ---------------------------------------------------------------------------
# Constantes ajustaveis (ajuste conforme o fabricante/idioma do aparelho)
# ---------------------------------------------------------------------------
DISPLAY_MENU_NAME = "Brilho da tela"                              # ou "Brilho e tela", "Display"
SCREEN_TIMEOUT_ITEM_NAME = "Apagamento automático de tela"           # ou "Tempo limite da tela",
                                                          # "Apagamento automático da tela"
TIMEOUT_OPTION_NAME = "5 minutos"                        # texto da opcao desejada

MAX_WAIT_SECONDS = 2     # tempo maximo de espera por um elemento aparecer na tela
POLL_INTERVAL = 0.5      # intervalo entre tentativas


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
# Passo 1: fechar todos os apps de terceiros em execucao
# ---------------------------------------------------------------------------
CLOSE_ALL_BUTTON_NAME = "Fechar"
def close_all_apps(device_id: str | None = None, max_attempts: int = 8) -> None:
    """
    Abre a tela de apps recentes (KEYCODE_APP_SWITCH = 187) e toca no
    botão de fechar/limpar tudo.

    Essa abordagem simula o gesto real do usuário, em vez de forçar o
    encerramento de cada pacote individualmente via `am force-stop`.

    Returns:
        True se o botão foi encontrado e tocado, False caso contrário.
    """
    run_adb(["shell", "input", "keyevent", "KEYCODE_HOME"], device_id)
    time.sleep(2)

    run_adb(["shell", "input", "keyevent", "187"], device_id)
    time.sleep(1)  # aguarda a tela de recentes abrir

    close_button = find_element_by_name(CLOSE_ALL_BUTTON_NAME, device_id)
    if not close_button:
        print(
            f"[NÃO ENCONTRADO] Botão '{CLOSE_ALL_BUTTON_NAME}' não apareceu na tela de recentes. "
            "Rode dump_screen_elements() nesta tela para descobrir o texto exato "
            "usado pelo seu dispositivo (varia por fabricante)."
        )
        return False

    tap_element(close_button, device_id)
    print("Todos os apps recentes foram fechados.")
    return True


# ---------------------------------------------------------------------------
# Passo 2: abrir o app de Configuracoes
# ---------------------------------------------------------------------------
def open_settings(device_id: str | None = None) -> None:
    """Abre o app de Configuracoes do Android."""
    run_adb(["shell", "am", "start", "-a", "android.settings.SETTINGS"], device_id)
    time.sleep(1.5)  # aguarda a tela carregar
    print("App de Configurações aberto.")


# ---------------------------------------------------------------------------
# Captura da hierarquia de UI (uiautomator dump)
# ---------------------------------------------------------------------------
def get_ui_dump(device_id: str | None = None) -> ET.Element:
    """Gera o dump da hierarquia de UI atual e retorna a raiz da arvore XML."""
    remote_path = "/sdcard/window_dump.xml"
    local_path = "window_dump.xml"

    run_adb(["shell", "uiautomator", "dump", remote_path], device_id)
    run_adb(["pull", remote_path, local_path], device_id)
    run_adb(["shell", "rm", remote_path], device_id)

    tree = ET.parse(local_path)
    return tree.getroot()


def dump_screen_elements(device_id: str | None = None) -> None:
    """
    Utilitario de apoio: imprime todos os textos/content-desc/resource-id
    visiveis na tela atual. Util para descobrir os nomes corretos dos menus
    no seu dispositivo antes de ajustar as constantes no topo do script.
    """
    root = get_ui_dump(device_id)
    for node in root.iter("node"):
        text = node.get("text", "")
        desc = node.get("content-desc", "")
        res_id = node.get("resource-id", "")
        if text or desc:
            print(f"text='{text}' | content-desc='{desc}' | resource-id='{res_id}'")


# ---------------------------------------------------------------------------
# Busca de elemento por nome (text ou content-desc), com espera (retry)
# ---------------------------------------------------------------------------
def find_element_by_name(
    name: str,
    device_id: str | None = None,
    timeout: float = MAX_WAIT_SECONDS
) -> dict | None:
    """
    Procura um elemento cujo `text` ou `content-desc` contenha `name`.
    Tenta novamente durante ate `timeout` segundos, util quando a tela
    ainda esta carregando.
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


# ---------------------------------------------------------------------------
# Busca de elemento por resource-id, com espera (retry)
# ---------------------------------------------------------------------------
def find_element_by_resource_id(
    resource_id: str,
    device_id: str | None = None,
    timeout: float = MAX_WAIT_SECONDS
) -> dict | None:
    """Procura um elemento cujo `resource-id` seja igual ao informado, com retry."""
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
# Utilitarios de toque
# ---------------------------------------------------------------------------
def get_element_center(element: dict) -> tuple[int, int]:
    """Calcula o ponto central do elemento a partir do atributo 'bounds'."""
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


# ---------------------------------------------------------------------------
# Passo 3 a 5: navegar ate Tela > Apagamento automatico > 5 minutos
# ---------------------------------------------------------------------------
def set_screen_timeout_to_5_minutes(device_id: str | None = None) -> bool:
    """
    Navega pelo menu de Configuracoes ate encontrar e ajustar o item de
    apagamento automatico da tela para 5 minutos.

    Returns:
        True se o fluxo foi concluido com sucesso, False caso algum
        elemento nao tenha sido encontrado.
    """
    # 1) Entrar no menu "Tela"
    display_menu = find_element_by_name(DISPLAY_MENU_NAME, device_id)
    if not display_menu:
        return False
    tap_element(display_menu, device_id)

    # 2) Encontrar o item de apagamento automatico da tela

    timeout_item = None

    for i in range(5):
        timeout_item = find_element_by_name(SCREEN_TIMEOUT_ITEM_NAME, device_id)
        if timeout_item:
            continue
        run_adb(["shell", "input", "swipe", "1000", "1000", "250", "250"], device_id)

    if timeout_item == None:
        return False

    tap_element(timeout_item, device_id)

    # 3) Selecionar a opcao "5 minutos" na lista/dialogo que abrir
    option_5_min = find_element_by_name(TIMEOUT_OPTION_NAME, device_id)
    if not option_5_min:
        print(
            "Dica: rode dump_screen_elements() nesta tela para descobrir "
            "o texto exato da opção de 5 minutos no seu dispositivo."
        )
        return False
    tap_element(option_5_min, device_id)

    print("Apagamento automático da tela ajustado para 5 minutos com sucesso.")
    return True


# ---------------------------------------------------------------------------
# Fluxo principal
# ---------------------------------------------------------------------------
def run_full_flow(device_id: str | None = None) -> None:
    print("=== Passo 1: Fechando todos os apps ===")
    close_all_apps(device_id)

    print("\n=== Passo 2: Abrindo Configurações ===")
    open_settings(device_id)
    print("\n=== Passos 3-5: Navegando até Tela > Apagamento automático ===")
    success = set_screen_timeout_to_5_minutes(device_id)

    close_all_apps(device_id)

if __name__ == "__main__":
    run_full_flow()