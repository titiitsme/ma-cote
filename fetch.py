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
    pts = [(t, c) for t, c in zip(r["timestamp"], r["indicators"]["quote"][0]["close"]) if c]
    m = r.get("meta", {})
    prix, quand = m.get("regularMarketPrice"), m.get("regularMarketTime")
    if pas == "1d" and pts and prix and quand:
        # dernier point = dernier cours officiel, comme affiché en ligne
        if quand // 86400 > pts[-1][0] // 86400: pts.append((quand, prix))
        else: pts[-1] = (pts[-1][0], prix)
    return pts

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
        dollars = k == "Action" and "." not in s
        if dollars: u = "$"   # actions américaines affichées en dollars
        data.append({"t": code, "n": nom, "k": k, "u": u,
            "h": [round(c, 4) for _, c in an], "d": [t for t, _ in an],
            "j": [round(c, 4) for _, c in jour], "jt": [t for t, _ in jour]})
        if dollars: data[-1]["e"] = [round(euros(t, c), 4) for t, c in an]   # en euros, pour le portefeuille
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
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

SOURCES = [("Le Figaro", "https://www.lefigaro.fr/rss/figaro_bourse.xml", "lefigaro.fr"),
           ("franceinfo", "https://www.franceinfo.fr/economie/bourse.rss", "franceinfo.fr")]

def lire_flux(url, source):
    titres = []
    for item in ET.fromstring(ouvrir(url).read()).iter("item"):
        titre, lien = item.findtext("title", "").strip(), item.findtext("link", "").strip()
        try: quand = int(parsedate_to_datetime(item.findtext("pubDate")).timestamp())
        except Exception: quand = 0
        if titre and lien.startswith("http"):
            titres.append({"titre": titre, "lien": lien, "source": source, "t": quand})
    return sorted(titres, key=lambda a: -a["t"])[:20]

def actualites():
    """Pour chaque média : son flux direct ET Google Actualités, pour éviter un flux figé."""
    tout, vus = [], set()
    for source, flux, site in SOURCES:
        secours = f"https://news.google.com/rss/search?q=bourse+site:{site}+when:7d&hl=fr&gl=FR&ceid=FR:fr"
        titres = []
        for url in (flux, secours):
            try:
                lus = lire_flux(url, source)
                print(source, len(lus), "titres, dernier :", time.strftime("%d/%m %H:%M", time.gmtime(lus[0]["t"])) if lus else "-", url)
                titres += lus
            except Exception as e:
                print("Erreur flux", source, url, e)
        gardes = 0
        for a in sorted(titres, key=lambda a: -a["t"]):
            cle = a["titre"].split(" - ")[0].lower()
            if cle not in vus and gardes < 30:
                vus.add(cle); tout.append(a); gardes += 1
    return sorted(tout, key=lambda a: -a["t"])

# Articles propres à chaque action (Google Actualités, 7 derniers jours)
RECHERCHES = {"WPEA": "ETF MSCI World", "OR-G": "cours de l'or", "ARGENT": "cours de l'argent métal",
              "BRENT": "pétrole Brent", "WTI": "pétrole WTI", "V": "Visa action", "F": "Ford action",
              "MA": "Mastercard action", "OR": "L'Oréal action"}

def actus_action(d):
    nom = RECHERCHES.get(d["t"], '"' + d["n"].split(" (")[0] + '" bourse')
    url = "https://news.google.com/rss/search?q=" + urllib.request.quote(nom + " when:7d") + "&hl=fr&gl=FR&ceid=FR:fr"
    try:
        trouves = []
        for item in ET.fromstring(ouvrir(url).read()).iter("item"):
            source = item.findtext("source", "Google Actualités")
            titre = item.findtext("title", "").rsplit(" - ", 1)[0].strip()
            lien = item.findtext("link", "").strip()
            try: quand = int(parsedate_to_datetime(item.findtext("pubDate")).timestamp())
            except Exception: quand = 0
            if titre and lien.startswith("http"):
                trouves.append({"titre": titre, "lien": lien, "source": source, "t": quand})
        time.sleep(0.3)
        return sorted(trouves, key=lambda a: -a["t"])[:6]
    except Exception as e:
        print("Erreur actus", d["t"], e)
        return []

for d in data:
    if d["k"] != "Obligation":
        d["actus"] = actus_action(d)
print("Articles par action :", sum(len(d.get("actus", [])) for d in data))

with open("data.json", "w") as f:
    json.dump({"maj": int(time.time()), "actions": data, "actus": actualites()}, f)
