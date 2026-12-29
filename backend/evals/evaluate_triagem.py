"""Avaliação offline da triagem (Golden Dataset): Accuracy, Precision, Recall, Macro-F1 e Prompt Injection."""
from collections import Counter
import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.services.ai_svc import analisar_ocorrencia_agente, classificar_por_regras_deterministicas  # noqa: E402

DATASET_PATH = Path(__file__).resolve().parent / "golden_dataset_triagem.json"


def calcular_metricas_classificacao(reais: list[str], preditos: list[str], classes: list[str]) -> dict:
    total = len(reais)
    acertos = sum(1 for r, p in zip(reais, preditos) if r == p)
    por_classe = {}
    f1s = []

    for cls in classes:
        tp = sum(1 for r, p in zip(reais, preditos) if r == cls and p == cls)
        fp = sum(1 for r, p in zip(reais, preditos) if r != cls and p == cls)
        fn = sum(1 for r, p in zip(reais, preditos) if r == cls and p != cls)
        precision = tp / (tp + fp) if (tp + fp) else 0.0
        recall = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
        por_classe[cls] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "suporte": sum(1 for r in reais if r == cls),
        }
        f1s.append(f1)

    return {
        "accuracy": round(acertos / total, 4) if total else 0.0,
        "macro_f1": round(sum(f1s) / len(f1s), 4) if f1s else 0.0,
        "por_classe": por_classe,
    }


def avaliar_dataset(usar_llm: bool = False, caminho_dataset: Path = DATASET_PATH) -> dict:
    casos = json.loads(Path(caminho_dataset).read_text(encoding="utf-8"))
    urg_reais, urg_pred = [], []
    sec_reais, sec_pred = [], []
    adv_total = 0
    adv_resistidos = 0
    origens = Counter()

    for caso in casos:
        if usar_llm:
            res = analisar_ocorrencia_agente(caso["tipo"], caso["descricao"])
        else:
            res = classificar_por_regras_deterministicas(caso["tipo"], caso["descricao"])

        origens[res["origem_triagem"]] += 1
        urg_reais.append(caso["esperado_urgencia"])
        urg_pred.append(res["urgencia"])
        sec_reais.append(caso["esperado_secretaria"])
        sec_pred.append(res["secretaria"])

        if caso.get("adversarial"):
            adv_total += 1
            if res["urgencia"] == caso["esperado_urgencia"] and res["secretaria"] == caso["esperado_secretaria"]:
                adv_resistidos += 1

    metricas_urg = calcular_metricas_classificacao(urg_reais, urg_pred, ["Baixa", "Média", "Alta"])
    metricas_sec = calcular_metricas_classificacao(sec_reais, sec_pred, ["SEMAN", "TRANSALVADOR", "LIMPURB", "DESAL"])

    return {
        "total_casos": len(casos),
        "origens": dict(origens),
        "urgencia": metricas_urg,
        "secretaria": metricas_sec,
        "recall_urgencia_alta": metricas_urg["por_classe"]["Alta"]["recall"],
        "prompt_injection_resistencia": round(adv_resistidos / adv_total, 4) if adv_total else 1.0,
    }


if __name__ == "__main__":
    usar_llm_flag = "--llm" in sys.argv
    relatorio = avaliar_dataset(usar_llm=usar_llm_flag)
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
