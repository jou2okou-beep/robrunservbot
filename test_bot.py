from bot import open_servers, render

now = 1_797_820_000_000
region = {"id": "eu", "name": "Europe", "nextScheduledTs": now + 3_600_000,
          "closed": [{"id": 1, "name": "Ferme", "startTs": now - 9_000_000}],
          "servers": [{"id": 2, "name": "Vieux", "startTs": now - 7_200_000},
                      {"id": 3, "name": "Neuf", "startTs": now - 60_000}]}

assert [s["name"] for s in open_servers(region)] == ["Vieux", "Neuf"]
out = render([region], now)
assert "Ferme" not in out and "🆕 **Neuf**" in out and "🆕 **Vieux**" not in out
assert out.index("Neuf") < out.index("Vieux")  # plus récent en premier
big = dict(region, servers=[{"id": i, "name": "X" * 40, "startTs": now} for i in range(100)])
assert len(render([big], now)) <= 2000
print("ok")
