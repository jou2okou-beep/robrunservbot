"""Met à jour un message Discord avec les serveurs Veteran ouverts de ROB RUN (source : metaforge.app)."""
import json
import os
import time
import urllib.error
import urllib.request

API = "https://metaforge.app/api/rob-run/servers?type=veterans&region={}"
REGIONS = os.environ.get("REGIONS", "eu,na").split(",")
STATE = "state.json"
NEW_MS = 30 * 60 * 1000  # un serveur ouvert depuis moins de 30 min est marqué NOUVEAU
FLAGS = {"eu": "🇪🇺", "na": "🇺🇸"}


def http(method, url, body=None):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "robrun-veteran-bot", "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or "null")


def open_servers(region):
    # shortcut: la clé de la liste des serveurs ouverts n'a pas été vue (réponse tronquée) ; on prend toute liste de serveurs sauf "closed".
    lists = [v for k, v in region.items() if k != "closed" and isinstance(v, list) and v and isinstance(v[0], dict) and "startTs" in v[0]]
    return [s for lst in lists for s in lst]


def render(regions, now_ms):
    lines = ["# 🎖️ Serveurs Veteran — ROB RUN", f"Mis à jour <t:{now_ms // 1000}:R>", ""]
    for r in regions:
        servers = sorted(open_servers(r), key=lambda s: -s["startTs"])
        lines.append(f"## {FLAGS.get(r['id'], '')} {r['name']} — {len(servers)} ouvert(s)")
        if r.get("unavailable"):
            lines.append("⚠️ Données indisponibles pour le moment")
        for s in servers:
            new = "🆕 " if now_ms - s["startTs"] < NEW_MS else ""
            lines.append(f"- {new}**{s['name']}** — ouvert <t:{s['startTs'] // 1000}:R>")
        if r.get("nextScheduledTs"):
            lines.append(f"⏭️ Prochaine ouverture prévue <t:{r['nextScheduledTs'] // 1000}:R>")
        lines.append("")
    text = "\n".join(lines)
    if len(text) > 2000:  # limite Discord
        text = text[:1950].rsplit("\n", 1)[0] + "\n… (liste coupée)"
    return text


def main():
    regions = []
    for rid in REGIONS:
        data = http("GET", API.format(rid))
        if data.get("type") != "veterans" or data["region"]["id"] != rid:
            raise SystemExit(f"L'API n'a pas renvoyé veterans/{rid} : type={data.get('type')} region={data['region']['id']}")
        if not open_servers(data["region"]):
            print("Aucune liste de serveurs ouverts trouvée, clés :", list(data["region"].keys()))
        regions.append(data["region"])

    content = render(regions, int(time.time() * 1000))
    hook = os.environ["DISCORD_WEBHOOK_URL"].split("?")[0]
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if state.get("message_id"):
        try:
            http("PATCH", f"{hook}/messages/{state['message_id']}", {"content": content})
            return
        except urllib.error.HTTPError as e:
            if e.code != 404:  # 404 = message supprimé, on en reposte un
                raise
    msg = http("POST", hook + "?wait=true", {"content": content})
    json.dump({"message_id": msg["id"]}, open(STATE, "w"))
    print("Nouveau message créé, pense à l'épingler :", msg["id"])


if __name__ == "__main__":
    main()
