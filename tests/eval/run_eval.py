import json

from pharma_agent.config import get_agent


def main():
    agente = get_agent()
    with open("data/golden_set.jsonl", encoding="utf-8") as f:
        casos = [json.loads(line) for line in f if line.strip()]
    ok_count = 0
    for c in casos:
        res = agente.invoke({"pregunta": c["pregunta"], "traza": []}, config={"configurable": {"thread_id": f"eval-{c['id']}"}})
        resp = (res.get("respuesta") or "").lower()
        passed = any(k.lower() in resp for k in c["esperado"])
        ok_count += int(passed)
        print(f"[{'PASS' if passed else 'FAIL'}] #{c['id']} ({c['tipo']}) lat={res.get('latencia_s')}s costo={res.get('costo_usd_estimado')} traza={res.get('traza')}")
    print(f"Resumen: {ok_count}/{len(casos)}")

if __name__ == "__main__":
    main()
