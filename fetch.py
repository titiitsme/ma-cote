import json, time, urllib.request
from bisect import bisect_right

def groupe(k, u, texte):
    return [(k, u, *x.split("|")) for x in texte.split(";")]

LISTE = (
  groupe("ETF", "€", "WPEA.PA|WPEA|iShares MSCI World PEA")
+ groupe("Action", "€", "MSFT|MSFT|Microsoft;NVDA|NVDA|Nvidia;AAPL|AAPL|Apple;GOOGL|GOOGL|Alphabet;AMZN|AMZN|Amazon;META|META|Meta;TSLA|TSLA|Tesla;NFLX|NFLX|Netflix;AMD|AMD|AMD;AVGO|AVGO|Broadcom;KO|KO|Coca-Cola;MCD|MCD|McDonald's;DIS|DIS|Disney;NKE|NKE|Nike;V|V|Visa;JPM|JPM|JPMorgan;MC.PA|MC|LVMH;OR.PA|OR|L'Oréal;RMS.PA|RMS|Hermès;TTE.PA|TTE|TotalEnergies;AIR.PA|AIR|Airbus;SAN.PA|SAN|Sanofi;BNP.PA|BNP|BNP Paribas;SU.PA|SU|Schneider Electric;AI.PA|AI|Air Liquide;RNO.PA|RNO|Renault;ASML.AS|ASML|ASML")
+ groupe("Indice", "pts", "^FCHI|CAC40|CAC 40;^STOXX50E|SX5E|Euro Stoxx 50;^GDAXI|DAX|DAX (Allemagne);^FTSE|FTSE|FTSE 100 (Londres);^GSPC|SP500|S&P 500;^IXIC|NASDAQ|Nasdaq;^DJI|DOW|Dow Jones;^N225|NIKKEI|Nikkei 225;^HSI|HSI|Hang Seng")
+ groupe("Matière", "$", "BZ=F|BRENT|Pétrole Brent (baril);CL=F|WTI|Pétrole WTI (baril);GC=F|OR-G|Or (once);SI=F|ARGENT|Argent (once)")
)
LISTE += groupe("Action", "€", "INTC|INTC|Intel;ORCL|ORCL|Oracle;ADBE|ADBE|Adobe;UBER|UBER|Uber;PYPL|PYPL|PayPal;SPOT|SPOT|Spotify;SBUX|SBUX|Starbucks;WMT|WMT|Walmart;PFE|PFE|Pfizer;LLY|LLY|Eli Lilly;XOM|XOM|ExxonMobil;BA|BA|Boeing;F|F|Ford;MA|MA|Mastercard;KER.PA|KER|Kering;BN.PA|BN|Danone;CS.PA|CS|AXA;GLE.PA|GLE|Société Générale;ACA.PA|ACA|Crédit Agricole;DG.PA|DG|Vinci;ENGI.PA|ENGI|Engie;ORA.PA|ORA|Orange;CA.PA|CA|Carrefour;ML.PA|ML|Michelin;SAF.PA|SAF|Safran;CAP.PA|CAP|Capgemini;UBI.PA|UBI|Ubisoft;SAP.DE|SAP|SAP;SIE.DE|SIE|Siemens;BMW.DE|BMW|BMW;ADS.DE|ADS|Adidas;RACE.MI|RACE|Ferrari")
OBLIGATIONS = {"US10":("IRLTLT01USM156N","États-Unis"), "DE10":("IRLTLT01DEM156N","Allemagne"),
  "JP10":("IRLTLT01JPM156N","Japon"), "IN10":("INDIRLTLT01STM","Inde"), "GB10":("IRLTLT01GBM156N","Royaume-Uni"),
  "FR10":("IRLTLT01FRM156N","France"), "IT10":("IRLTLT01ITM156N","Italie"), "CA10":("IRLTLT01CAM156N","Canada")}

def ouvrir(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return urllib.request.urlopen(req, timeout=20)

def lire(s, periode="1y", pas="1d"):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(s)}?range={periode}&interval={pas}"
    r = json.load(ouvrir(url))["chart"]["result"][0]
    time.sleep(0.5)
    return [(t, c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]

change = lire("EURUSD=X")
jours = [t // 86400 for t, _ in change]
def euros(t, prix):
    return prix / change[max(bisect_right(jours, t // 86400) - 1, 0)][1]

data = []
for k, u, s, code, nom in LISTE:
    try:
        an, jour = lire(s), []
        try: jour = lire(s, "1d", "5m")
        except Exception as e: print("Pas de séance", s, e)
        if k == "Action" and "." not in s:
            an = [(t, euros(t, c)) for t, c in an]
            jour = [(t, euros(t, c)) for t, c in jour]
        data.append({"t": code, "n": nom, "k": k, "u": u,
            "h": [round(c, 4) for _, c in an], "d": [t for t, _ in an],
            "j": [round(c, 4) for _, c in jour], "jt": [t for t, _ in jour]})
    except Exception as e:
        print("Erreur", s, e)

for code, (serie, pays) in OBLIGATIONS.items():
    try:
        lignes = ouvrir(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}").read().decode().split()[1:]
        pts = [l.split(",") for l in lignes]
        pts = [(d, float(v)) for d, v in pts if v not in ("", ".")][-24:]
        data.append({"t": code, "n": f"Obligation 10 ans {pays}", "k": "Obligation", "u": "%",
            "h": [v for _, v in pts], "d": [int(time.mktime(time.strptime(d, "%Y-%m-%d"))) for d, _ in pts]})
    except Exception as e:
        print("Erreur", code, e)

if not data:
    raise SystemExit("Aucun cours récupéré")
with open("data.json", "w") as f:
    json.dump({"maj": int(time.time()), "actions": data}, f)
