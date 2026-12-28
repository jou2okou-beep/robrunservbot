"""Met à jour un message Discord avec les serveurs Veteran ouverts de ROB RUN (source : metaforge.app)."""
import json
import os
import time
import urllib.error
import urllib.request

API = "https://metaforge.app/api/rob-run/servers?type=veterans&region={}&page={}"
REGIONS = os.environ.get("REGIONS", "eu").split(",")
STATE = "state.json"
NEW_MS = 30 * 60 * 1000  # un serveur ouvert depuis moins de 30 min est marqué NOUVEAU
PING_MAX_AGE_MS = 60 * 60 * 1000  # on ne pingue que les serveurs ouverts depuis moins d'1 h
SHOWN = 15  # par région, pour tenir dans les 2000 caractères d'un message Discord
FLAGS = {"eu": "🇪🇺", "na": "🇺🇸"}


def http(method, url, body=None):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "robrun-veteran-bot", "Content-Type": "application/json"},
                                 data=json.dumps(body).encode() if body else None)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or "null")


def render(regions, now_ms):
    lines = ["# 🎖️ Serveurs Veteran — ROB RUN", f"Mis à jour <t:{now_ms // 1000}:R>", ""]
    for r in regions:
        servers = sorted(r["servers"], key=lambda s: -s["startTs"])
        lines.append(f"## {FLAGS.get(r['id'], '')} {r['name']} — {len(servers)} ouvert(s)")
        if r.get("unavailable"):
            lines.append("⚠️ Données indisponibles pour le moment")
        for s in servers[:SHOWN]:
            new = "🆕 " if now_ms - s["startTs"] < NEW_MS else ""
            lines.append(f"- {new}**{s['name']}** — ouvert <t:{s['startTs'] // 1000}:R>")
        if len(servers) > SHOWN:
            lines.append(f"… et {len(servers) - SHOWN} plus anciens")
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
        page, pages, servers = 1, 1, []
        while page <= pages:  # l'API pagine par 25
            data = http("GET", API.format(rid, page))
            if data.get("type") != "veterans" or data["region"]["id"] != rid:
                raise SystemExit(f"L'API n'a pas renvoyé veterans/{rid} : type={data.get('type')} region={data['region']['id']}")
            servers += data["servers"]
            pages, page = data["pages"], page + 1
        regions.append(dict(data["region"], servers=list({s["id"]: s for s in servers}.values())))  # doublons possibles entre pages

    now_ms = int(time.time() * 1000)
    content = render(regions, now_ms)
    hook = os.environ["DISCORD_WEBHOOK_URL"].split("?")[0]
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}

    current = {s["id"]: (r, s) for r in regions for s in r["servers"]}
    if "seen" in state:  # au tout premier passage on mémorise sans pinger les serveurs déjà ouverts
        # l'API pagine pendant que la liste bouge : un vieux serveur peut sauter un scan puis "réapparaître", d'où le filtre d'âge
        new = [(r, s) for i, (r, s) in current.items() if i not in state["seen"] and now_ms - s["startTs"] < PING_MAX_AGE_MS]
        if new:
            text = "@everyone 🎖️ Nouveau serveur Veteran !\n" + "\n".join(
                f"- {FLAGS.get(r['id'], '')} **{s['name']}** — ouvert <t:{s['startTs'] // 1000}:R>" for r, s in new)
            if state.get("ping_id"):  # on supprime le ping précédent pour ne garder que le dernier
                try:
                    http("DELETE", f"{hook}/messages/{state['ping_id']}")
                except urllib.error.HTTPError as e:
                    if e.code != 404:  # 404 = déjà supprimé à la main
                        raise
            state["ping_id"] = http("POST", hook + "?wait=true", {"content": text[:2000], "allowed_mentions": {"parse": ["everyone"]}})["id"]
    state["seen"] = sorted(current)

    if state.get("message_id"):
        try:
            http("PATCH", f"{hook}/messages/{state['message_id']}", {"content": content})
        except urllib.error.HTTPError as e:
            if e.code != 404:  # 404 = message supprimé, on en reposte un
                raise
            state.pop("message_id")
    if not state.get("message_id"):
        state["message_id"] = http("POST", hook + "?wait=true", {"content": content})["id"]
        print("Nouveau message créé, pense à l'épingler :", state["message_id"])
    json.dump(state, open(STATE, "w"))

if __name__ == "__main__":
    main()
