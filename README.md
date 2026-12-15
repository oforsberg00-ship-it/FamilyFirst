# Passar det

Sajten som svarar på om babyskyddet passar barnvagnen, och som samlar begagnad barnutrustning på ett ställe.
Kompatibilitetsdatabasen ligger i `site/compat.json`. Sidan Köp och sälj hämtar aktiva annonser för barnvagnar,
babyskydd, bilbarnstolar, adaptrar och vagnstillbehör från Traderas officiella API varje timme, och märker de
annonser som passar besökarens vagn och babyskydd. Varje annons länkar till Tradera, där köpet sker.

(Repot hette tidigare Skidsök. Samma Tradera-konto och samma nycklar används.)

## Vad som finns i mappen

| Fil | Vad den gör |
|---|---|
| `scripts/kategorier.py` | Kategorierna för barnutrustning (adaptrar, babyskydd, vagnar, tillbehör). Lägg till sökord här om något hamnar fel. |
| `scripts/matchning.py` | Känner igen vagn- och babyskyddsmodeller i annonsrubriker, utifrån `site/compat.json`. |
| `site/compat.json` | Kompatibilitetsdatabasen: vilken vagn, adapter och vilket babyskydd som passar ihop. |
| `scripts/fetch_tradera.py` | Hämtar annonser från Tradera och sparar dem i `site/data.json`. Behöver inga extra paket. |
| `site/index.html` | Själva sajten: start, guiden Kolla passform, säkerhet, Köp och sälj och Om oss. |
| `.github/workflows/uppdatera.yml` | Får GitHub att hämta nya annonser varje timme och publicera sajten gratis. |
| `.env.example` | Mall för dina nycklar. |
| `test/mock_api.py` | Låtsas-API för att testa utan riktiga nycklar. |

## 1. Testa på din dator

1. Installera Python 3.10 eller senare: https://www.python.org/downloads/
2. Kopiera `.env.example` till en ny fil som heter `.env` och fyll i applikations-id och nyckel från Traderas Developer Center.
3. Öppna en terminal i mappen och kör:

   ```
   python scripts/fetch_tradera.py
   cd site
   python -m http.server 8000
   ```

4. Öppna http://localhost:8000 i webbläsaren.

## 2. Publicera gratis på GitHub Pages

1. Skapa ett nytt repo på GitHub, till exempel `skidsok`, och ladda upp mappen. Filen `.env` följer inte med.
   Obs: GitHub Pages är gratis för publika repon. Koden syns då, men nycklarna gör det inte.
2. I repot: **Settings → Secrets and variables → Actions → New repository secret**. Lägg till
   `TRADERA_APP_ID` och `TRADERA_APP_KEY`.
3. **Settings → Pages → Source:** välj **GitHub Actions**.
4. **Actions → Uppdatera annonser och publicera → Run workflow**. Efter någon minut finns sajten på
   `https://<ditt-användarnamn>.github.io/skidsok/`, och den uppdateras sedan varje timme.

## Regler från Tradera att följa

- Hämta bara via API:et, aldrig genom att skrapa tradera.com.
- Länka varje annons till Tradera och ange Tradera som källa (görs redan i sidfoten och på korten).
- Använd inte annonserna för att träna AI-modeller.
- Gränsen är 10 000 anrop per dygn och metod. En körning använder ungefär 10–30 anrop.

## Vilka Tradera-kategorier som hämtas

Skriptet letar upp Traderas kategorier vars namn innehåller barnvagn, bilbarnstol eller babyskydd, och skriver ut
dem i loggen under Actions. Vill du styra själv: lägg till hemligheten `TRADERA_CATEGORY_IDS`, till exempel `1000483,1000486`.

## Nästa steg

1. Bevakningar: "säg till när ... dyker upp", med notis i mobilen.
2. Egna annonser från privatpersoner och butiker.
3. Sidor per märke och modell, så att sajten hittas på Google.
4. Fler källor när avtal finns, och sedan Norden.

## Nya produkter från barnbutiker (provision)

`scripts/fetch_feeds.py` hämtar butikernas produktflöden från affiliatenätverk och lägger in barnvagnar, babyskydd, adaptrar och tillbehör bredvid de begagnade annonserna. Länkarna i flödena innehåller din affiliatekod, så köp via sajten ger provision.

1. Skapa ett publisher-konto hos Awin, Partner-ads och/eller Adtraction och ansök till butikernas program (t.ex. Babyshop, BabySam, Jollyroom).
2. När du är godkänd: kopiera flödes-URL:en (Awin: *Create-a-Feed*, CSV · Partner-ads: produktfeed, XML · Adtraction: Google Shopping-XML).
3. Lägg in alla flöden som en enda GitHub-hemlighet med namnet `FEEDS`:

```json
[
  {"name": "Babyshop", "url": "FLÖDES-URL", "format": "partnerads"},
  {"name": "BabySam", "url": "FLÖDES-URL", "format": "awin"},
  {"name": "Butik X", "url": "FLÖDES-URL", "format": "google"}
]
```

Saknas `FEEDS` hoppar steget över sig självt. Ett trasigt flöde stoppar inte de andra.
