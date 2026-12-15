"""Låtsas-API som efterliknar Traderas svar, för att testa hämtaren utan riktiga nycklar."""
import json, sys
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer

CATS = [{"id": 1, "name": "Barn & Baby", "childCategories": [
    {"id": 21, "name": "Barnvagnar & tillbehör", "childCategories": [{"id": 211, "name": "Barnvagnar", "childCategories": []}, {"id": 212, "name": "Tillbehör", "childCategories": []}]},
    {"id": 22, "name": "Bilbarnstolar & babyskydd", "childCategories": []},
    {"id": 23, "name": "Leksaker", "childCategories": []}]}]
now = datetime.now(timezone.utc)
TITLES = {
    21: [("Bugaboo Fox adapter för Maxi-Cosi babyskydd", 212, 300, None), ("Emmaljunga NXT90 Classic Duovagn", 211, 2000, None),
         ("Bugaboo Butterfly 2 adapter babyskydd", 212, 250, None), ("Joolz Day5 adaptrar till babyskydd", 212, None, 200),
         ("Cybex Gazelle S syskonvagn", 211, 4500, None), ("Åkpåse Joolz grå", 212, 350, None)],
    22: [("Maxi-Cosi Pebble Plus babyskydd okrockad", 22, 600, None), ("Cybex Cloud Z i-Size Babyskydd med Bilstolsbas", 22, None, 2800),
         ("BeSafe iZi Go Modular X1 i-Size", 22, 900, None), ("Axkid Minikid 3 bakåtvänd bilbarnstol", 22, 2500, None)],
}

def items(cat, page):
    out = []
    for i, (t, c, bin_, bid) in enumerate(TITLES.get(cat, [])):
        iid = cat * 1000 + page * 100 + i
        out.append({"id": iid, "shortDescription": t, "categoryId": c, "buyItNowPrice": bin_, "maxBid": bid,
                    "bidCount": 2 if bid else 0, "endDate": (now + timedelta(hours=5 + i * 20)).isoformat(),
                    "itemUrl": f"https://www.tradera.com/item/{iid}", "isEnded": False,
                    "imageLinks": [{"url": f"https://example.com/{i}.jpg", "format": "jpg"}], "thumbnailLink": None})
    return out

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, obj):
        b = json.dumps(obj).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        assert self.headers["X-App-Id"] and self.headers["X-App-Key"]
        self.send(CATS)
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert body["categoryId"] in (21, 22), body["categoryId"]
        p = body["pageNumber"]
        self.send({"totalNumberOfItems": 20, "totalNumberOfPages": 1, "items": items(body["categoryId"], p), "errors": []})

HTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
