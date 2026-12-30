from fastapi.testclient import TestClient

import pharma_agent.adapters.inbound.api.main as api_mod


class FakeAgent:
    def invoke(self, payload, config=None):
        return {
            "intent": "consultar_anexo1",
            "respuesta": "Grado A [anexo.pdf | Pág. 107]",
            "pendiente_confirmacion": False,
            "latencia_s": 0.2,
            "tokens_estimados": 50,
            "costo_usd_estimado": 0.000015,
            "traza": ["seguridad: OK", "rag_anexo1: 1 chunks"],
        }

def test_health_y_chat():
    orig = api_mod.get_agent
    api_mod.get_agent = lambda: FakeAgent()
    try:
        client = TestClient(api_mod.app)
        assert client.get("/health").status_code == 200
        r = client.post("/chat", json={"pregunta": "¿Qué es Grado A?"})
        assert r.status_code == 200 and "Grado A" in r.json()["respuesta"]
    finally:
        api_mod.get_agent = orig
