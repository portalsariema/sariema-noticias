"""Uma rodada completa do robô, sem o Claude aberto: coleta, escreve, faz a capa, guarda ou publica, sobe o site.
O Agendador do Windows chama este arquivo (LIGAR-ROBO.bat). Para parar: crie ROBO_PAUSADO.txt ou use DESLIGAR-ROBO.bat."""
import json, sys
from pathlib import Path

import canais, painel, redator, robo

AQUI = Path(__file__).parent


def main():
    if (AQUI / "ROBO_PAUSADO.txt").exists():
        return print("robô pausado")
    R = robo.coletar()
    feitas, notas = [], []
    if redator.ligado():
        C = robo.conf()
        hoje = sum(1 for n in painel.ler(painel.NOT, []) if n.get("robo") and n["data"][:10] == robo.agora()[:10])
        for p in robo.pendentes(40)[:max(0, min(4, C["por_dia"] * 2 - hoje))]:
            m = redator.escrever(p)
            if "titulo" not in m:
                notas.append(f"{p['titulo'][:60]}: {m['motivo']}")
                if m.get("descartar"):
                    robo.marcar(p["id"], "descartada")
                if m.get("parar"):
                    break
                continue
            r = robo.criar(m)
            (feitas if r["ok"] else notas).append(f"{m['titulo'][:70]}: {r.get('situacao') or r['motivo']}")
            if not r["ok"]:
                robo.marcar(p["id"], "recusada")
    else:
        notas.append("sem chave da IA: só coletei pautas")
    if any("publicada" in f for f in feitas) and canais.ligados()["site"]:
        try:
            canais.subir_site(AQUI / "publico")
        except canais.Erro as ex:
            notas.append(f"não subi o site: {ex}")
    R.update(feitas=feitas, notas=notas)
    robo.gravar(robo.DADOS / "robo-ultima.json", R)
    painel.anotar("robô", f"{R['novas']} pauta(s), {len(feitas)} matéria(s)")
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
