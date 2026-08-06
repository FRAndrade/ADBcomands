"""
adb_toolkit.py
================
Script de referência para integração entre comandos ADB e Python.

Objetivo: reunir funções úteis do dia a dia em testes de smartphones Android,
usando o módulo `subprocess` para executar comandos ADB via linha de comando.

Pré-requisitos:
- ADB instalado e disponível no PATH (Android SDK Platform Tools)
- Dispositivo conectado via USB (com depuração USB ativada) ou por rede (adb connect)
- Rodar `adb devices` para confirmar que o aparelho está reconhecido

Uso:
    python adb_toolkit.py
"""
import os
import subprocess
import time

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

    result = subprocess.run(
        base_cmd,
        capture_output=True,
        text=True
    )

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


def get_battery_status(device_id: str | None = None) -> str:
    """Retorna informações de bateria (nível, status de carga, temperatura, etc.)."""
    return run_adb(["shell", "dumpsys", "battery"], device_id)


# ---------------------------------------------------------------------------
# Modo avião
# ---------------------------------------------------------------------------
def set_airplane_mode(enabled: bool, device_id: str | None = None) -> None:
    """
    Ativa ou desativa o modo avião.

    Necessário atualizar o setting global e também broadcastar a mudança,
    para que a UI e os rádios (Wi-Fi, dados móveis, etc.) reajam.
    """
    value = "1" if enabled else "0"
    run_adb(["shell", "settings", "put", "global", "airplane_mode_on", value], device_id)
    #run_adb(["shell", "am", "broadcast","-a", "android.intent.action.AIRPLANE_MODE","--ez", "state", "true" if enabled else "false"
    #], device_id)

    status = "ATIVADO" if enabled else "DESATIVADO"
    print(f"Modo avião {status}.")


def is_airplane_mode_on(device_id: str | None = None) -> bool:
    """Verifica se o modo avião está ativo."""
    result = run_adb(["shell", "settings", "get", "global", "airplane_mode_on"], device_id)
    return result == "1"


# ---------------------------------------------------------------------------
# Wi-Fi e dados móveis
# ---------------------------------------------------------------------------
def set_wifi(enabled: bool, device_id: str | None = None) -> None:
    """Ativa ou desativa o Wi-Fi (requer Android 6+ e permissões adequadas)."""
    action = "enable" if enabled else "disable"
    run_adb(["shell", "svc", "wifi", action], device_id)


def set_mobile_data(enabled: bool, device_id: str | None = None) -> None:
    """Ativa ou desativa os dados móveis."""
    action = "enable" if enabled else "disable"
    run_adb(["shell", "svc", "data", action], device_id)


# ---------------------------------------------------------------------------
# Instalação / desinstalação de apps
# ---------------------------------------------------------------------------
def install_apk(apk_path: str, device_id: str | None = None) -> str:
    """Instala um APK no dispositivo."""
    return run_adb(["install", "-r", apk_path], device_id)


def uninstall_app(package_name: str, device_id: str | None = None) -> str:
    """Desinstala um app pelo nome do pacote."""
    return run_adb(["uninstall", package_name], device_id)


def list_installed_packages(device_id: str | None = None) -> str:
    """Lista todos os pacotes instalados no dispositivo."""
    return run_adb(["shell", "pm", "list", "packages"], device_id)


# ---------------------------------------------------------------------------
# Captura de tela e gravação
# ---------------------------------------------------------------------------
def take_screenshot(local_path: str = "screenshot.png", device_id: str | None = None) -> None:
    """Tira um screenshot e traz o arquivo para a máquina local."""
    remote_path = "/sdcard/screenshot.png"
    run_adb(["shell", "screencap", "-p", remote_path], device_id)
    run_adb(["pull", remote_path, local_path], device_id)
    run_adb(["shell", "rm", remote_path], device_id)
    print(f"Screenshot salvo em: {local_path}")


def get_logcat(lines: int = 200, device_id: str | None = None) -> str:
    """Retorna as últimas N linhas do logcat (útil para investigar crashes)."""
    return run_adb(["logcat", "-d", "-t", str(lines)], device_id)


def clear_logcat(device_id: str | None = None) -> None:
    """Limpa o buffer do logcat."""
    run_adb(["logcat", "-c"], device_id)


# ---------------------------------------------------------------------------
# Reiniciar / desligar
# ---------------------------------------------------------------------------
def reboot_device(device_id: str | None = None) -> None:
    """Reinicia o dispositivo."""
    run_adb(["reboot"], device_id)


# ---------------------------------------------------------------------------
# Exemplo de uso
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("=== Dispositivos conectados ===")
    print(list_devices())

    print("\n=== Modelo e versão ===")
    print("Modelo:", get_device_model())
    print("Android:", get_android_version())

    print("\n=== Testando modo avião ===")
    set_airplane_mode(True)
    print("Status modo avião:", is_airplane_mode_on())
    time.sleep(5)
    set_airplane_mode(False)
    print("Status modo avião:", is_airplane_mode_on())

    #print("\n=== Bateria ===")
    #print(get_battery_status())
