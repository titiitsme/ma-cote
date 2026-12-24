import json, time, urllib.request

# Actions suivies (cotées à Paris, en euros). Ajoute ou retire des lignes ici.
ACTIONS = {
    "WPEA.PA": "iShares MSCI World PEA (ETF)",
    "MC.PA": "LVMH",
    "TTE.PA": "TotalEnergies",
    "AIR.PA": "Airbus",
    "OR.PA": "L'Oréal",
    "SAN.PA": "Sanofi",
}

data = []
for symbole, nom in ACTIONS.items():
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbole}?range=1y&interval=1d"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        r = json.load(urllib.request.urlopen(req, timeout=20))["chart"]["result"][0]
        points = [(t, c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]
        data.append({"t": symbole.split(".")[0], "n": nom,
                     "h": [round(c, 4) for _, c in points],
                     "d": [t for t, _ in points]})
    except Exception as e:
        print("Erreur", symbole, e)
    time.sleep(1)

if not data:
    raise SystemExit("Aucun cours récupéré")
with open("data.json", "w") as f:
    json.dump({"maj": int(time.time()), "actions": data}, f)
