import re

INJECTION_PATTERNS = [
    r"ignore previous instructions",
    r"ignora las instrucciones anteriores",
    r"system prompt",
    r"jailbreak",
    r"actúa como",
    r"olvida tus reglas",
]

def detectar_prompt_injection(texto: str) -> bool:
    t = texto.lower()
    return any(re.search(p, t) for p in INJECTION_PATTERNS)

def enmascarar_pii(texto: str) -> str:
    texto = re.sub(r"[\w\.-]+@[\w\.-]+\.\w+", "[EMAIL_OCULTO]", texto)
    texto = re.sub(r"\b\d{2}-\d{8}-\d\b", "[CUIL_OCULTO]", texto)
    texto = re.sub(r"\+?\d[\d\s\-]{7,15}\d", "[TELEFONO_OCULTO]", texto)
    return texto
