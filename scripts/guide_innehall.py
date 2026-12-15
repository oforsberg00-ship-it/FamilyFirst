"""Innehållet i guiden. Varje påstående som kommer utifrån har en källa i KALLOR.

Ändra texten här. bygg_sidor.py gör om den till sidor under site/guide/.
Format för avsnitt: (rubrik, [stycke eller lista, ...], [källnycklar]). En lista (list) blir punktlista.
"""

UPPDATERAD = "december 2026"

KALLOR = {
    "tv": ("Trafikverket: Barn som färdas i bil",
           "https://www.trafikverket.se/resa-och-trafik/trafiksakerhet/sakerhet-pa-vag/sakerhet-i-bil/barn-i-bil/"),
    "ts": ("Transportstyrelsen: Så skyddar du barnen, regler och tips",
           "https://www.transportstyrelsen.se/sv/vagtrafik/trafikregler-och-vagmarken/trafikregler/i-fordonet/sa-skyddar-du-barnen---regler-och-tips/"),
    "tsrek": ("Transportstyrelsen m.fl.: Barn i bil, nationell rekommendation (PDF)",
              "https://transportstyrelsen.se/globalassets/global/vag/trafikregler/vag--och-trafiknyheter/barn-i-bil/s9109_barn_i_bil_rekommendation.pdf"),
    "tvpdf": ("Trafikverket: Säkerhet i bilen (broschyr, PDF)",
              "https://www.regeringen.ax/sites/default/files/attachments/page/sakerhet-i-bilen-trafikverket.pdf"),
    "1177": ("Region Jönköping via 1177: Säkert i bilen (PDF)",
             "https://www.1177.se/globalassets/1177/regional/jonkoping/media/dokument/barn--gravid/sakerhet-i-bilen/100364_ak_sakert_i_bilen_lattlast_160713_liten.pdf"),
    "sis": ("SIS/TK 242: Svenska rekommendationer om bilbarnstolars livslängd, 2021 (PDF via Folksam)",
            "https://stat.folksam.se/media/svenska-rekommendationer-bilbarnstol_tcm5-62486.pdf"),
    "folksam_tv4": ("TV4: Hälften av barnen hade överlevt, om Folksams analys av dödsolyckor",
                    "https://www.tv4.se/artikel/1zyNAzBuCmHarx6HbjJmMs/haelften-av-barnen-hade-oeverlevt-bilolyckorna-med-raett-skydd"),
    "folksam_bilweb": ("Bilweb: Varnar för olagliga bilbarnstolar, om Folksams test 2025",
                       "https://bilweb.se/nyheter/442/varnar-for-olagliga-bilbarnstolar"),
    "vibil": ("Vi Bilägare: Många barn färdas osäkert i bilen",
              "https://www.vibilagare.se/nyheter/manga-barn-fardas-osakert-i-bilen?page=3"),
    "hurbra": ("Hurbra: När kan barn åka framåtvänt?", "https://hurbra.se/nar-kan-barn-aka-framatvant/"),
    "kv": ("Konsumentverket: Köpa av privatperson", "https://konsumentverket.se/en/articles/buying-from-a-private-individual"),
    "ye": ("Your Europe (EU): Reklamationsrätt och garantier", "https://europa.eu/youreurope/reklamationsratt"),
    "stokke": ("Stokke: Säkerhets- och återkallelseinformation",
               "https://www.stokke.com/SWE/sv-se/customer-service/legal/safety-and-recall-information.html"),
    "twist": ("TV4: Barnvagn återkallas, om Twistshake Tour och Konsumentverket",
              "https://www.tv4.se/artikel/6vVXOrtbOkJi8rYNhgj014/barnvagn-aterkallas"),
    "gate": ("EU:s Safety Gate, varningar för farliga produkter", "https://ec.europa.eu/safety-gate-alerts/"),
    "fdm": ("FDM (Danmark): Kan du købe autostolen brugt?", "https://fdm.dk/guides/autostole/kan-du-kobe-autostolen-brugt"),
    "cybex": ("Cybex: Skillnaden mellan R44 och R129", "https://www.cybex-online.com/en/gb/safety-regulations.html"),
    "cybex15": ("Cybex: Säkerhetsregler, R129 och bakåtvänt till 15 månader",
                "https://cybex-online.com/en/de/safety-regulations.html"),
    "which": ("Which?: Bilbarnstolar, R129 och i-Size förklarat",
              "https://www.which.co.uk/reviews/child-car-seats/child/stage-group?page=3"),
    "maxi": ("Maxi-Cosi: Vad är R129 och i-Size?", "https://www.maxi-cosi.co.uk/c/node/1519"),
    "tvv": ("Madeformums: Tvåtimmarsregeln för babyskydd", "https://madeformums.com/news/the-2-hour-car-seat-rule-what-you-need-to-know"),
}

ARTIKLAR = [
    {
        "slug": "passar-babyskyddet-pa-vagnen",
        "titel": "Passar babyskyddet på vagnen? Så kollar du",
        "kort": "Modell, adapter och källa. Tre saker att kontrollera innan du köper.",
        "desc": "Så avgör du om ett babyskydd passar din barnvagn: exakt modell, rätt adapter och var uppgiften kommer ifrån. Vanliga misstag och hur du undviker dem.",
        "ingress": "Att babyskyddet och vagnen kommer från samma märke betyder inte att de passar ihop. Det avgörs av exakt modell och av vilken adapter som finns.",
        "avsnitt": [
            ("Så fungerar det", [
                "De flesta babyskydd sitter fast på vagnens chassi med en adapter. Adaptern är gjord för en viss vagnserie och för ett visst babyskydd, eller en grupp babyskydd. Vissa vagnar har fästen inbyggda, och då behövs ingen adapter.",
            ], []),
            ("Kolla tre saker innan du köper", [[
                "Vagnens exakta modell och generation. Nyare generationer har ofta andra fästen. Därför tar vi till exempel inte med Joolz Aer2 eller UPPAbaby Minu V3 förrän vi hittat en säker källa.",
                "Babyskyddets exakta modell. Cybex Cloud T, Cloud G och Aton S2 är olika modeller, även om de har samma märke.",
                "Adapterns exakta namn. Samma vagn kan ha flera adaptrar, och bara en av dem passar ditt babyskydd.",
            ]], []),
            ("Vem säger att det passar?", [
                "Hos oss kommer varje svar från vagnstillverkarens egen lista över godkända babyskydd, och källan står vid svaret. Finns babyskyddet inte på listan svarar vi nej och länkar till listan. Tillverkaren av babyskyddet kan ibland ha godkänt fler vagnar än vagnens tillverkare listar. Saknas ert babyskydd, fråga även dem.",
            ], []),
            ("Köp adaptern samtidigt", [
                "Adaptrar kan sluta säljas. Stokke har till exempel slutat sälja sin adapter Multi till flera vagnar. Köper du begagnad vagn, kolla att adaptern går att få tag på innan du bestämmer dig.",
            ], []),
            ("Läs alltid bruksanvisningen", [
                "Viktgränser och anvisningar för vagn, adapter och babyskydd gäller före allt annat, även före vår guide.",
            ], []),
        ],
        "faq": [
            ("Passar alla babyskydd på alla barnvagnar?",
             "Nej. Det beror på vagnens modell, babyskyddets modell och vilken adapter som finns. Använd vår guide eller tillverkarens egen kompatibilitetslista.", []),
            ("Går det att kombinera babyskydd och barnvagn av olika märken?",
             "Ofta ja, med rätt adapter. Många vagnar har adaptrar med samma fäste som Maxi-Cosi, och då passar ofta babyskydd från Maxi-Cosi, BeSafe, Cybex och fler. Men samma fäste betyder inte att kombinationen är godkänd. Den ska finnas på tillverkarens lista. Kolla er kombination i vår guide, där varje svar har källan.", []),
            ("Varför står det Inte godkänt när babyskyddet har samma fäste?",
             "Vagnens tillverkare har en lista över babyskydd som får användas med adaptern, och just ert babyskydd finns inte med. Det kan bero på vikt, form eller att kombinationen inte är testad. Använd den inte förrän vagnens eller babyskyddets tillverkare har godkänt den.", []),
        ],
    },
    {
        "slug": "kopa-begagnat-babyskydd-och-barnvagn",
        "titel": "Köpa begagnat babyskydd och barnvagn tryggt",
        "kort": "Krockat skydd, ålder, återkallelser och vad du har för rättigheter vid privatköp.",
        "desc": "Så köper du begagnat babyskydd och barnvagn tryggt: krock och ålder, återkallelser, märkning och dina rättigheter när du köper av en privatperson.",
        "ingress": "Begagnat sparar pengar, men en barnvagn och särskilt ett babyskydd ska du köpa med vaksamhet. Här är det du bör kolla innan du betalar.",
        "avsnitt": [
            ("Babyskyddet: krockat eller för gammalt", [
                "Ett babyskydd som har varit med om en krock ska bytas, även om ingen satt i det. Det står i de svenska rekommendationerna om bilbarnstolars livslängd. Där står också att stolen bör bytas efter att krockkudden löst ut eller vid andra kraftiga skador på bilen.",
                "Samma rekommendationer anger en livslängd på ungefär tio år, räknat från inköpsdagen. Den kan vara kortare eller längre beroende på användning, slitage och förvaring. Långvarig sol och värme kan korta livslängden.",
                "Byt också stolen om selar är slitna, bälteslås kärvar eller delar saknas och inte går att laga.",
            ], ["sis"]),
            ("Du kan inte se om en stol krockat", [
                "En skada på en bilbarnstol syns inte alltid. Därför är säljaren avgörande. Fråga rakt ut om stolen varit med om en krock, när den köptes och om den varit lånad eller uthyrd. Är du osäker, köp inte.",
                "Dansk konsumentorganisation FDM ger samma råd: köp inte en stol med skador, eller som har lagats hemma, till exempel med tejp.",
            ], ["sis", "fdm"]),
            ("Titta efter godkännandemärkningen", [
                "Stolen ska vara märkt med ett E som visar att den är godkänd i Europa. Transportstyrelsen anger att skyddet ska vara godkänt enligt reglemente 44 eller 129.",
                "Folksam varnar dessutom för att den som handlar på utländska säljsajter kan hitta bilbarnstolar som är olagliga i Sverige.",
            ], ["1177", "tsrek", "folksam_bilweb"]),
            ("Kolla om modellen är återkallad", [
                "Barnvagnar och barnprodukter återkallas ibland. Stokke har till exempel återkallat vissa YOYO3-vagnar med serienummer under en viss gräns, och Twistshake har återkallat vagnen Tour eftersom ramen kunde knäckas.",
                "Sök på modellnamnet hos Konsumentverket och i EU:s Safety Gate innan du köper. Titta på serienumret på vagnen, ofta på en etikett.",
            ], ["stokke", "twist", "gate"]),
            ("Dina rättigheter när du köper av en privatperson", [
                "När du köper av en privatperson har du inte samma skydd som när du köper av ett företag. Det gäller även på Tradera, Blocket och i Facebook-grupper. Konsumentköplagens regler och EU:s reklamationsrätt gäller inte. I stället gäller köplagen, och en del av den kan parterna avtala bort.",
                "Tänk därför så här: titta noga innan du köper, be om bilder och kvitto, skriv ner vad ni kommit överens om och betala på ett sätt som går att spåra.",
            ], ["kv", "ye"]),
            ("Checklista innan du betalar", [[
                "Har babyskyddet varit med om en krock? Be säljaren svara tydligt.",
                "Hur gammalt är det? Räkna från inköpsdagen och sikta på högst ungefär tio år.",
                "Är selar, lås och justering hela och går de lätt?",
                "Finns märkning med E och godkännande enligt R44 eller R129?",
                "Är modellen eller serienumret återkallat? Sök hos Konsumentverket och Safety Gate.",
                "Finns adaptern till din vagn? Se vår guide för att kolla att kombinationen passar.",
            ]], []),
        ],
        "faq": [
            ("Kan jag köpa ett begagnat babyskydd?",
             "Det går, men bara om du litar på säljaren och vet att skyddet inte krockat. En krockskada syns inte alltid, och rekommendationen är att byta ett skydd som krockat. Känner du inte till historiken, köp nytt.", ["sis", "fdm"]),
            ("Hur länge håller ett babyskydd?",
             "De svenska rekommendationerna anger ungefär tio år från inköpsdagen. Den kan vara kortare eller längre beroende på slitage, förvaring och typ av stol.", ["sis"]),
            ("Vilka rättigheter har jag när jag köper begagnat av en privatperson?",
             "Betydligt färre än mot ett företag. Konsumentköplagen och EU:s reklamationsrätt gäller inte, och köplagen går delvis att avtala bort. Kontrollera därför varan noga innan du betalar.", ["kv", "ye"]),
            ("Hur kollar jag om en barnvagn är återkallad?",
             "Sök på modellnamnet hos Konsumentverket och i EU:s Safety Gate, och titta på serienumret på vagnen. Tillverkare som Stokke har egna sidor där du kan kontrollera serienumret.", ["stokke", "gate"]),
        ],
    },
    {
        "slug": "bakatvant-i-bilen",
        "titel": "Bakåtvänt i bilen: hur länge, krockkudde och lag",
        "kort": "Hur länge barnet ska sitta bakåtvänt, och varför krockkudden måste vara avstängd.",
        "desc": "Hur länge ska barnet sitta bakåtvänt i bilen? Svenska rekommendationer, vad lagen säger, krockkudde och varför många vänder för tidigt.",
        "ingress": "Det säkraste för små barn är att sitta bakåtvänt, betydligt längre än många tror. Här är vad myndigheterna rekommenderar.",
        "avsnitt": [
            ("Rekommendationen: minst fyra år", [
                "Trafikverket rekommenderar att barn sitter bakåtvänt till minst fyra till fem års ålder, gärna längre. Transportstyrelsen och flera andra myndigheter och organisationer står bakom en gemensam nationell rekommendation om minst fyra års ålder.",
                "Skälet är att ett bakåtvänt skydd tar emot krafterna i en krock och skyddar huvud och nacke. Enligt Trafikverket löper små barn i framåtvända stolar fem gånger högre risk att dödas eller skadas svårt än barn i bakåtvända.",
            ], ["tv", "tsrek", "tvpdf"]),
            ("Vad säger lagen?", [
                "Enligt lagen ska barn som är kortare än 135 centimeter använda en särskild skyddsanordning, till exempel babyskydd, bilbarnstol, bältesstol eller bälteskudde. Det finns ingen allmän lagstadgad åldersgräns för när barnet får vändas framåt. Det är en rekommendation.",
            ], ["tvpdf", "hurbra"]),
            ("Krockkudden måste vara avstängd", [
                "Ett babyskydd eller en bakåtvänd bilbarnstol får aldrig sitta på en plats där krockkudden är inkopplad. Transportstyrelsen beskriver kombinationen som livsfarlig.",
                "Placeringen fram eller bak är likvärdig ur krocksynpunkt, så länge krockkudden är avstängd. Många väljer baksätet, och 1177 rekommenderar att babyskyddet sitter så långt från stolen framför som möjligt.",
            ], ["ts", "tsrek", "1177"]),
            ("Många vänder för tidigt", [
                "Kontroller utanför förskolor har visat att 43 procent av treåringarna åkte framåtvänt. Folksam har analyserat dödsolyckor med barn och sett att nästan hälften av de små barnen kunde ha överlevt i en bakåtvänd stol.",
                "Att barnet får böja benen är varken obekvämt eller farligt, enligt Folksam.",
            ], ["vibil", "folksam_tv4"]),
            ("Och i-Size?", [
                "Stolar som godkänts enligt i-Size, alltså R129, ska ha barnet bakåtvänt till minst 15 månader. Det är ett minimum. Den svenska rekommendationen ligger betydligt högre.",
            ], ["cybex15"]),
        ],
        "faq": [
            ("Hur länge ska barnet sitta bakåtvänt?",
             "Minst fyra till fem års ålder, gärna längre. Det rekommenderar Trafikverket, och Transportstyrelsen anger minst fyra år.", ["tv", "tsrek"]),
            ("Måste jag vända barnet framåt vid fyra år?",
             "Nej. Så länge barnet får plats i sin bakåtvända stol och inte överskrider stolens gränser är det säkrare att fortsätta. Lagen anger ingen ålder för att vända.", ["hurbra", "tv"]),
            ("Får babyskyddet sitta i framsätet?",
             "Bara om krockkudden på passagerarplatsen är avstängd. Annars är det livsfarligt. Placeringen fram eller bak är likvärdig ur krocksynpunkt.", ["ts", "tsrek"]),
            ("Vad säger lagen om bilbarnstol?",
             "Barn som är kortare än 135 cm ska använda en särskild skyddsanordning, godkänd enligt reglemente 44 eller 129.", ["tvpdf", "tsrek"]),
        ],
    },
    {
        "slug": "i-size-r129-och-r44",
        "titel": "i-Size, R129 och R44 förklarat",
        "kort": "Vad märkningarna betyder, och vad de inte säger om barnvagnen.",
        "desc": "Vad är i-Size, R129 och R44? Skillnaden mellan längdbaserade och viktbaserade bilbarnstolar, sidokrocktest och vad det betyder när du väljer babyskydd.",
        "ingress": "Märkningarna på babyskyddet kan vara förvirrande. Här är vad de betyder, och vad de inte avgör.",
        "avsnitt": [
            ("R44 och R129", [
                "R44 och R129 är två europeiska regelverk för bilbarnstolar. Båda är tillåtna sida vid sida. Transportstyrelsen anger att skyddet ska vara godkänt enligt reglemente 44 eller 129.",
                "R44-stolar delas in efter barnets vikt. Men barn växer olika, och ett barn kan väga rätt för stolen medan huvudet redan sticker upp över kanten. R129-stolar utgår i stället från barnets längd.",
            ], ["tsrek", "cybex"]),
            ("Vad är bättre med R129?", [
                "R129 har med ett sidokrocktest i godkännandet. Det har inte R44. Barnet ska också sitta bakåtvänt till minst 15 månader, och reglerna ska göra stolarna enklare att montera rätt.",
            ], ["which", "cybex15"]),
            ("Vad är i-Size?", [
                "i-Size är en del av R129. En i-Size-stol sitter med Isofix och passar i alla bilplatser som är godkända för i-Size. Då behöver du inte leta i långa listor över bilmodeller. Bilar märks ofta inte som helhet, utan enskilda platser kan vara godkända, så titta i bilens instruktionsbok.",
            ], ["maxi", "cybex"]),
            ("Säger i-Size något om barnvagnen?", [
                "Nej. i-Size handlar om hur stolen passar i bilen. Om babyskyddet passar på en viss barnvagn avgörs av vagnens adapter. Ett nytt i-Size-skydd kan alltså sakna adapter till din vagn, och ett äldre skydd kan ha en.",
            ], []),
        ],
        "faq": [
            ("Vad är skillnaden mellan R44 och R129?",
             "R44 utgår från barnets vikt, R129 från längden. R129 har dessutom sidokrocktest och kräver att barnet sitter bakåtvänt till minst 15 månader.", ["cybex", "which", "cybex15"]),
            ("Är R44-stolar förbjudna?",
             "Nej. Skyddet ska vara godkänt enligt R44 eller R129, och de gäller parallellt. Titta efter E-märkningen och godkännandet på stolen.", ["tsrek", "cybex"]),
            ("Vad betyder i-Size?",
             "En del av R129 som innebär att stolen passar på alla bilplatser som är godkända för i-Size, och monteras med Isofix. Det säger inget om vilken barnvagn stolen passar på.", ["maxi", "cybex"]),
        ],
    },
]

# Frågor som inte hör till en enskild artikel
EXTRA_FAQ = [
    ("Hur länge får barnet ligga i babyskyddet?",
     "En vanlig tumregel är högst två timmar i sträck, som många tillverkare och föräldrasajter återger. Följ alltid tillverkarens bruksanvisning, och ta upp barnet för en paus. Kontrollera att barnets huvud inte sticker upp över stolens kant.", ["tvv", "cybex"]),
]
