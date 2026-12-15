# Historik över begagnatmarknaden

Varje körning av GitHub Actions sparar en ögonblicksbild av alla aktiva Tradera-annonser för barnvagnar,
babyskydd, bilbarnstolar och adaptrar. Historiken ligger på grenen `historik` och byggs av `scripts/historik.py`.

## Filer på grenen `historik`

| Fil | Innehåll |
| --- | --- |
| `aktiva.json` | Alla annonser som syns just nu: första och senaste observation, pris, Köp nu-pris, bud, sluttid, skick, annonstyp (auktion, Köp nu eller butik) och modell, om den känns igen. |
| `avslutade/ÅÅÅÅ-MM.jsonl` | En rad per annons som har försvunnit, med trolig utgång och slutpris. |
| `korningar.jsonl` | En rad per körning. Visar hur tät insamlingen har varit. |
| `statistik.json` | Sammanställning per kategori, vagnmodell och babyskydd: antal, medianpris, andel sålda, medianslutpris och mediantid till försäljning. |

## Hur utgången bedöms

Traderas sökning visar bara aktiva annonser, så utgången bedöms när en annons försvinner:

- **såld_auktion**: sluttiden har passerat och annonsen hade bud. Slutpriset är det högsta bud vi såg. Om vi inte såg auktionen den sista timmen får den `slutpris_minst: true`, eftersom det riktiga slutpriset troligen är högre. I `statistik.json` visar `slutpriser_som_ar_minstvarden` hur många sådana som ingår.
- **osåld**: sluttiden har passerat utan bud.
- **såld_köp_nu**: försvann före sluttiden och hade ett Köp nu-pris. Troligen köpt för det priset.
- **borttagen**: försvann före sluttiden utan Köp nu-pris, till exempel såld utanför Tradera eller borttagen.

Körningen sker på GitHub Actions, gratis för öppna repon, och använder inga Claude-krediter. GitHub hoppar ofta över schemalagda körningar i små repon, så schemat försöker varje timme plus två extra gånger per dygn. I praktiken blir det minst en till två körningar om dagen. `korningar.jsonl` visar exakt när insamlingen har skett. Ju tätare körningarna är, desto säkrare blir slutpriser och tider.

Om repot inte har någon aktivitet på 60 dagar stänger GitHub av schemat och skickar först ett mejl. Den dagliga sparningen av historiken räknas normalt som aktivitet.

## Integritet

Inga säljarnamn, säljar-id eller kontaktuppgifter sparas. Traderas sökning anger ingen ort, så statistik per region går inte att få härifrån.
