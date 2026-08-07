"""
read_parameter.py
==================
Lê o valor único contido em um arquivo XML simples, no formato:

    <parameter>valor</parameter>

Uso:
    python read_parameter.py
"""

import xml.etree.ElementTree as ET

XML_FILE = "parameter-1.xml"


def read_parameter(file_path: str = XML_FILE) -> str:
    """
    Lê o arquivo XML informado e retorna o valor de texto contido
    no elemento raiz.

    Args:
        file_path: caminho para o arquivo XML.

    Returns:
        O valor (texto) contido no elemento raiz do XML.
    """
    tree = ET.parse(file_path)
    root = tree.getroot()
    return (root.text or "").strip()


if __name__ == "__main__":
    valor = read_parameter()
    print(f"Valor lido de '{XML_FILE}': {valor}")
