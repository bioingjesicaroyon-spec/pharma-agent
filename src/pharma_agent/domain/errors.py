class DomainError(Exception):
    """Error base del dominio."""

class DrugNotFoundError(DomainError):
    """No se encontraron registros para el criterio solicitado."""

class SecurityPromptInjectionError(DomainError):
    """Intento de prompt injection detectado."""
