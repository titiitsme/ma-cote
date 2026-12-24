import json, time, urllib.request
from bisect import bisect_right

# "symbole Yahoo": "nom affiché" (.PA = Paris, .AS = Amsterdam, sans suffixe = USA)
ACTIONS = {
    "WPEA.PA": "iShares MSCI World PEA (ETF)",
    "MSFT": "Microsoft", "NVDA": "Nvidia", "AAPL": "Apple",
    "GOOGL": "Alphabet (Google)", "AMZN": "Amazon", "META": "Meta",
    "TSLA": "Tesla", "NFLX": "Netflix", "AMD": "AMD", "AVGO": "Broadcom",
    "KO": "Coca-Cola", "MCD": "McDonald's", "DIS": "Disney",
    "NKE": "Nike", "V": "Visa", "JPM": "JPMorgan",
    "MC.PA": "LVMH", "OR.PA": "L'Oréal", "RMS.PA": "Hermès",
    "TTE.PA": "TotalEnergies", "AIR.PA": "Airbus", "SAN.PA": "Sanofi",
    "BNP.PA": "BNP Paribas", "SU.PA": "Schneider Electric",
    "AI.PA": "Air Liquide", "RNO.PA": "Renault", "ASML.AS": "ASML",
}

def lire(symbole):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbole}?range=1y&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    r = json.load(urllib.request.urlopen(req, timeout=20))["chart"]["result"][0]
    time.sleep(1)
    return [(t, c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]

change = lire("EURUSD=X")
jours = [t // 86400 for t, _ in change]

def en_euros(t, prix):
    i = max(bisect_right(jours, t // 86400) - 1, 0)
    return prix / change[i][1]

data = []
for symbole, nom in ACTIONS.items():
    try:
        points = lire(symbole)
        if "." not in symbole:
            points = [(t, en_euros(t, c)) for t, c in points]
        data.append({"t": symbole.split(".")[0], "n": nom,
                     "h": [round(c, 4) for _, c in points],
                     "d": [t for t, _ in points]})
    except Exception as e:
        print("Erreur", symbole, e)

if not data:
    raise SystemExit("Aucun cours récupéré")
with open("data.json", "w") as f:
    json.dump({"maj": int(time.time()), "actions": data}, f)
