from bot import render

now = 1_797_820_000_000
region = {"id": "eu", "name": "Europe", "nextScheduledTs": now + 3_600_000,
          "closed": [{"id": 1, "name": "Ferme", "startTs": now - 9_000_000}],
          "servers": [{"id": 2, "name": "Vieux", "startTs": now - 7_200_000},
                      {"id": 3, "name": "Neuf", "startTs": now - 60_000}]}

out = render([region], now)
assert "Ferme" not in out and "🆕 **Neuf**" in out and "🆕 **Vieux**" not in out
assert out.index("Neuf") < out.index("Vieux")  # plus récent en premier
big = dict(region, servers=[{"id": i, "name": "X" * 40, "startTs": now} for i in range(100)])
assert len(render([big, dict(big, id="na", name="NA")], now)) <= 2000
assert "et 85 plus anciens" in render([big], now)
print("ok")

# ping @everyone : seulement les serveurs jamais vus, et rien au tout premier passage
import json, os, tempfile
import bot
calls = []
bot.http = lambda m, u, b=None: calls.append((m, u, b)) or ({"id": "M"} if m in ("POST", "DELETE") else {"type": "veterans", "region": {"id": "eu", "name": "Europe"}, "servers": srv, "pages": 1})
bot.REGIONS = ["eu"]
os.environ["DISCORD_WEBHOOK_URL"] = "https://hook"
os.chdir(tempfile.mkdtemp())
srv = [{"id": 1, "name": "A", "startTs": now}]
bot.main()
assert not any("@everyone" in str(c[2]) for c in calls)  # premier passage : pas de ping
calls.clear(); srv = srv + [{"id": 2, "name": "B", "startTs": now}]
bot.main()
pings = [c for c in calls if "@everyone" in str(c[2])]
assert len(pings) == 1 and "**B**" in pings[0][2]["content"] and "**A**" not in pings[0][2]["content"]
assert json.load(open("state.json")) == {"message_id": "M", "seen": [1, 2], "ping_id": "M"}
assert not any(c[0] == "DELETE" for c in calls)  # pas d'ancien ping à supprimer
calls.clear(); srv = srv + [{"id": 3, "name": "C", "startTs": now}]
bot.main()
assert ("DELETE", "https://hook/messages/M", None) in calls  # l'ancien ping est supprimé avant le nouveau
assert [c[0] for c in calls if c[0] != "GET"][:2] == ["DELETE", "POST"]
calls.clear(); bot.main()
assert not any("@everyone" in str(c[2]) for c in calls)  # rien de nouveau : pas de ping
print("ok ping")
