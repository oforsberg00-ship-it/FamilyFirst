"""Hämtar tillverkarnas officiella bilistor (vilka bilar en bas är godkänd i) och gör om dem till data.

Körs i GitHub Actions (som når tillverkarnas servrar). Resultatet sparas på grenen "bilistor":
  rå/<id>.txt   texten ur PDF:en, för kontroll
  bilar.json    tolkad data: bas -> lista med bilar, årsmodeller och godkända platser

Bara tillverkarnas egna filer används. En lista läggs till i LISTOR nedan med sin källa.
"""
import json
import pathlib
import re
import sys
import urllib.request
from datetime import date

import pdfplumber

UT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "bilistor")
(UT / "ra").mkdir(parents=True, exist_ok=True)

# Varje lista: id, namn på basen, tillverkare, källa (tillverkarens egen fil) och format.
LISTOR = [
    {"id": "joie-i-base-encore", "bas": "Joie i-Base Encore", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-Encore/Joie-carseat-i-base-encore-fitting-list.pdf"},
    {"id": "joie-i-base-2", "bas": "Joie i-Base 2", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-2/Joie-carseat-i-base-2-fitting-list.pdf"},
    {"id": "joie-i-base-lx-2", "bas": "Joie i-Base LX 2", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-lx-2/Joie-carseat-i-base-lx-2-fitting-list.pdf"},
    {"id": "joie-i-base-advance", "bas": "Joie i-Base Advance", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-Advance/Joie-carseat-i-base-advance-fittig-list.pdf"},
    {"id": "joie-i-spin-360", "bas": "Joie i-Spin 360", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-360/Joie-carseat-i-spin-360-fitting-list.pdf"},
    {"id": "joie-spin-360-gti", "bas": "Joie spin 360 GTi", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Spin-360-GTi/Joie-carseat-spin-360-gti-fitting-list.pdf"},
    {"id": "joie-i-spin-multiway", "bas": "Joie i-Spin Multiway", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-Multiway/Joie-carseat-i-spin-multiway-fitting-list.pdf"},
    {"id": "joie-i-pivot-360", "bas": "Joie i-Pivot 360", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Pivot-360/Joie-carseat-i-pivot-360-fitting-list.pdf"},
    {"id": "joie-i-soren", "bas": "Joie i-Soren", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL//i-Soren/Joie-carseat-i-soren-fitting-list.pdf"},
    {"id": "joie-i-soren-2", "bas": "Joie i-Soren 2", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Soren-2/Joie-carseat-i-soren-2-fitting-list.pdf"},
    {"id": "joie-i-spin-360-max", "bas": "Joie i-Spin 360 Max", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-360-Max/Joie-carseat-i-spin-360-Max-fitting-list.pdf"},
    {"id": "joie-i-spin-360-compact", "bas": "Joie i-Spin 360 Compact", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-360-Compact/Joie-carseat-i-spin-360-Compact-fitting-list.pdf"},
    {"id": "joie-i-harbour-pro", "bas": "Joie i-Harbour Pro", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Harbour-Pro/Joie-signature-i-harbour-pro-fitting-list.pdf"},
    {"id": "joie-i-spin-xl", "bas": "Joie i-Spin XL", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-XL/Joie-signature-i-spin-xl-fitting-list.pdf"},
    {"id": "joie-i-spin-safe", "bas": "Joie i-Spin Safe", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-Safe/Joie-carseat-i-spin-safe-fitting-list.pdf"},
    {"id": "joie-i-harbour", "bas": "Joie i-Harbour", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Harbour/Joie-signature-i-harbour-fitting-list.pdf"},
    {"id": "joie-i-plenti", "bas": "Joie i-Plenti", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Plenti/Joie-signature-i-plenti-fitting-list.pdf"},
    {"id": "joie-i-irvana", "bas": "Joie i-Irvana", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Irvana/Joie-carseat-i-irvana-fitting-list.pdf"},
    # BeSafe byter filnamn när listan uppdateras. "sida" är produktsidan där aktuell fil står; URL:en slås upp vid hämtning.
    {"id": "besafe-stretch", "bas": "BeSafe Stretch² och Stretch B", "marke": "BeSafe", "format": "besafe", "typ": "bilbarnstol",
     "sida": "/en/car-seats/toddler-seats/besafe-stretch-2/", "monster": "stretch-b-car-list",
     "url": "https://www.besafe.com/499020/globalassets/inriverimages/commerce-besafe/besafe-stretch-b-car-list_2026-05-04-manual-603.pdf"},
    {"id": "besafe-beyond", "bas": "BeSafe Beyond² med Beyond Base", "marke": "BeSafe", "format": "besafe", "typ": "bilbarnstol",
     "sida": "/en/car-seats/isofix-bases/besafe-beyond-base/", "monster": "beyond-car-list",
     "url": "https://www.besafe.com/499023/globalassets/inriverimages/commerce-besafe/besafe-beyond-car-list_2026-05-04-manual-603.pdf"},
    {"id": "besafe-izi-twist-turn", "bas": "BeSafe iZi Twist B och iZi Turn B i-Size", "marke": "BeSafe", "format": "besafe", "typ": "bilbarnstol",
     "sida": "/en/car-seats/toddler-seats/besafe-izi-twist-i-size/", "monster": "izi-twist-b---turn-b-i-size-car-list",
     "url": "https://www.besafe.com/49901a/globalassets/inriverimages/commerce-besafe/besafe--izi-twist-b---turn-b-i-size-car-list_2026-05-01-manual-603.pdf"},
    # Klippan (klippan.fi). CarGO-listan är bara bilder (ingen text) och tolkas inte än.
    {"id": "klippan-opti129", "bas": "Klippan Opti129", "marke": "Klippan", "format": "klippan", "typ": "bilbarnstol",
     "url": "https://www.klippan.fi/files/Userinstructions/U11040_P05_Klippan%20Opti129%20Vehiclelist.pdf"},
    {"id": "klippan-cargo", "bas": "Klippan CarGO", "marke": "Klippan", "format": "inspektera", "typ": "bilbarnstol",
     "url": "https://klippan.mycashflow.fi/files/documents/PROOF_U11147-P02_240429_FIX-A6.pdf"},
    {"id": "klippan-kiss2plus", "bas": "Klippan KISS 2 Plus", "marke": "Klippan", "format": "klippan", "typ": "bilbarnstol",
     "spalter": [["ISOFIX", 100, 190], ["trepunktsbälte", 190, 300]],
     "url": "https://klippan.mycashflow.fi/files/documents/U10845-P02%20Vehicle%20list%20KISS2%20Plus.pdf"},
    # Joies kompatibilitetstabell för vagnar och babyskydd (bara bild-rutnät, sparas för granskning).
    {"id": "joie-vagnkompatibilitet", "bas": "Joie vagnkompatibilitet", "marke": "Joie", "format": "inspektera", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/S2966_GEN_CompatibilityCharts_GL.pdf"},
    # Vagnlistor (bara rutnät/tabeller) som sparas för granskning.
    {"id": "thule-spring-adapter", "bas": "Thule Spring adapterlista", "marke": "Thule", "format": "inspektera", "typ": "bilbarnstol",
     "url": "https://www.thule.com/-/s/approved/std.lang.all/38/58/783858.pdf?rev=11.1"},
    {"id": "easywalker-adapter", "bas": "Easywalker adapterlista", "marke": "Easywalker", "format": "inspektera", "typ": "bilbarnstol",
     "url": "https://cdn.shopify.com/s/files/1/0260/1749/7140/files/Car_seat_compatibility_EN_V06.pdf?v=1792508519"},
    # Nuna (nunababy.com / dl.nunababy.eu), samma upplägg som Joies listor
    {"id": "nuna-pipa-next", "bas": "Nuna Base next (PIPA next)", "marke": "Nuna", "format": "joie",
     "url": "https://nunababy.com/media/catalog/product/N/u/Nuna_PIPAnext_Fitting_List_FL_000034A_3222.pdf"},
    {"id": "nuna-arra-next", "bas": "Nuna Base next (ARRA next)", "marke": "Nuna", "format": "joie",
     "url": "https://nunababy.com/media/catalog/product/N/u/Nuna_ARRAnext_fitting_list_GL_de84.pdf"},
    {"id": "nuna-cari-next", "bas": "Nuna CARI next", "marke": "Nuna", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.nunababy.eu/Instruction_Manual/GL/CARI-next/Nuna_CARInext_FitGuide_GL.pdf"},
    {"id": "besafe-izi-modular-i-size-base", "bas": "BeSafe iZi Modular i-Size base", "marke": "BeSafe", "format": "besafe",
     "url": "https://www.besafe.com/globalassets/inriverimages/commerce-besafe/besafe-izi-modular-i-size-base-car-list_2026-05-01-manual-603.pdf"},
    # Egna listor för babyskydd som inte står på basens vanliga lista.
    {"id": "joie-i-level-pro-encore", "bas": "Joie i-Base Encore (i-Level Pro)", "marke": "Joie", "format": "joie", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level-Pro/Joie-signature-i-base-encore-fitting-list.pdf"},
    {"id": "joie-i-level-pro-lx-2", "bas": "Joie i-Base LX 2 (i-Level Pro)", "marke": "Joie", "format": "joie", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level-Pro/Joie-signature-i-base-lx-2-fitting-list.pdf"},
    {"id": "nuna-pipa-urbn", "bas": "Nuna PIPA urbn", "marke": "Nuna", "format": "joie", "url": "https://dl.nunababy.eu/Instruction_Manual/GL/Nuna_PIPAurbn_FitGuide.pdf"},
    {"id": "nuna-arra-flex", "bas": "Nuna ARRA flex", "marke": "Nuna", "format": "joie", "url": "https://nunababy.com/media/catalog/product/F/L/FL_000105A_GL_ARRAflex_Fitting_List_3679.pdf"},
    {"id": "uppababy-mesa-i-size", "bas": "UPPAbaby Mesa i-Size Base", "marke": "UPPAbaby", "format": "inspektera", "url": "https://uppababy.com/tw/wp-content/uploads/sites/20/2023/07/MESAiSIZE_CarFitList.pdf", "typ": "bilbarnstol"},
    # PROB
    {"id": "prob-i-Level-Recline-encore-signature", "bas": "prob-i-Level-Recline-encore-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level-Recline/Joie-signature-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Level-Recline-encore-carseat", "bas": "prob-i-Level-Recline-encore-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level-Recline/Joie-carseat-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Level-Recline-lx-2-signature", "bas": "prob-i-Level-Recline-lx-2-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level-Recline/Joie-signature-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Level-Recline-lx-2-carseat", "bas": "prob-i-Level-Recline-lx-2-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level-Recline/Joie-carseat-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Level-encore-signature", "bas": "prob-i-Level-encore-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level/Joie-signature-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Level-encore-carseat", "bas": "prob-i-Level-encore-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level/Joie-carseat-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Level-lx-2-signature", "bas": "prob-i-Level-lx-2-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level/Joie-signature-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Level-lx-2-carseat", "bas": "prob-i-Level-lx-2-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Level/Joie-carseat-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Sprint-encore-signature", "bas": "prob-Sprint-encore-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Sprint/Joie-signature-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Sprint-encore-carseat", "bas": "prob-Sprint-encore-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Sprint/Joie-carseat-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Sprint-lx-2-signature", "bas": "prob-Sprint-lx-2-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Sprint/Joie-signature-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Sprint-lx-2-carseat", "bas": "prob-Sprint-lx-2-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Sprint/Joie-carseat-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-calmi-R129-encore-signature", "bas": "prob-calmi-R129-encore-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/calmi-R129/Joie-signature-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-calmi-R129-encore-carseat", "bas": "prob-calmi-R129-encore-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/calmi-R129/Joie-carseat-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-calmi-R129-lx-2-signature", "bas": "prob-calmi-R129-lx-2-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/calmi-R129/Joie-signature-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-calmi-R129-lx-2-carseat", "bas": "prob-calmi-R129-lx-2-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/calmi-R129/Joie-carseat-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Calmi-R129-encore-signature", "bas": "prob-Calmi-R129-encore-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Calmi-R129/Joie-signature-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Calmi-R129-encore-carseat", "bas": "prob-Calmi-R129-encore-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Calmi-R129/Joie-carseat-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Calmi-R129-lx-2-signature", "bas": "prob-Calmi-R129-lx-2-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Calmi-R129/Joie-signature-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-Calmi-R129-lx-2-carseat", "bas": "prob-Calmi-R129-lx-2-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Calmi-R129/Joie-carseat-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Gemm-Recline-encore-signature", "bas": "prob-i-Gemm-Recline-encore-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Gemm-Recline/Joie-signature-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Gemm-Recline-encore-carseat", "bas": "prob-i-Gemm-Recline-encore-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Gemm-Recline/Joie-carseat-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Gemm-Recline-lx-2-signature", "bas": "prob-i-Gemm-Recline-lx-2-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Gemm-Recline/Joie-signature-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Gemm-Recline-lx-2-carseat", "bas": "prob-i-Gemm-Recline-lx-2-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Gemm-Recline/Joie-carseat-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Starter-encore-signature", "bas": "prob-i-Starter-encore-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Starter/Joie-signature-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Starter-encore-carseat", "bas": "prob-i-Starter-encore-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Starter/Joie-carseat-i-base-encore-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Starter-lx-2-signature", "bas": "prob-i-Starter-lx-2-signature", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Starter/Joie-signature-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-i-Starter-lx-2-carseat", "bas": "prob-i-Starter-lx-2-carseat", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Starter/Joie-carseat-i-base-lx-2-fitting-list.pdf", "typ": "bilbarnstol"},
    {"id": "prob-man-istarter", "bas": "prob-man-istarter", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Starter/Joie-signature-i-starter-instruction-manual.pdf", "typ": "bilbarnstol"},
    {"id": "prob-man-sprint", "bas": "prob-man-sprint", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Sprint/Joie-signature-sprint-with-i-base-encore-instruction-manual.pdf", "typ": "bilbarnstol"},
    {"id": "prob-man-sprint2", "bas": "prob-man-sprint2", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Sprint/Joie-signature-sprint-with-i-base-lx-2-instruction-manual.pdf", "typ": "bilbarnstol"},
    {"id": "prob-man-adapter", "bas": "prob-man-adapter", "marke": "Prob", "format": "inspektera", "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Adapter/Joie-assessories-adapters-instruction-manual.pdf", "typ": "bilbarnstol"},
    {"id": "prob-uppa-nu", "bas": "prob-uppa-nu", "marke": "Prob", "format": "inspektera", "url": "https://www.uppababy.nu/wp-content/uploads/2020/08/1018-MSB-CarFitList_V6.pdf", "typ": "bilbarnstol"},
    # SLUT PROB
]

# Kända bilmärken, för att dela "Volkswagen Golf VII" i märke och modell. Längsta först.
MARKEN = sorted("""Abarth|Aiways|Alfa Romeo|Alpine|Aston Martin|Audi|Bentley|BMW|BYD|Cadillac|Chevrolet|Chrysler|Citroën|Citroen|Cupra|Dacia|Daewoo|Daihatsu|Dodge|DS|DS Automobiles|Ferrari|Fiat|Fisker|Ford|Genesis|Honda|Hongqi|Hyundai|Infiniti|Isuzu|Jaguar|Jeep|Kia|Lada|Lamborghini|Lancia|Land Rover|Range Rover|Lexus|Lotus|Lucid|Lynk & Co|Maserati|Maxus|Mazda|Mercedes-Benz|Mercedes|MG|Mini|MINI|Mitsubishi|NIO|Nissan|Opel|Vauxhall|Peugeot|Polestar|Porsche|Renault|Rover|Saab|Seat|SEAT|Skoda|Škoda|Smart|smart|SsangYong|KGM|Subaru|Suzuki|Tesla|Toyota|VW|Volkswagen|Volvo|Xpeng|Zeekr|Leapmotor|Omoda|Jaecoo|Ora|GWM|Voyah|Lucid""".split("|"), key=len, reverse=True)
NORM_MARKE = {"VW": "Volkswagen", "Citroen": "Citroën", "Mercedes": "Mercedes-Benz", "MINI": "Mini", "SEAT": "Seat",
              "Škoda": "Skoda", "smart": "Smart", "DS Automobiles": "DS", "Vauxhall": "Opel",
              "Opel/Vauxhall": "Opel", "Landrover": "Land Rover", "CHERY": "Chery", "ZEEKR": "Zeekr",
              "Saic Maxus": "Maxus"}

AR = r"(?:19|20)\d\d"
# En rad i Joies lista: "SB! C4 Picasso (2014>) • ! X ! XXX" eller "Golf VII (2012 - 2020) • • X • - - -"
RAD_JOIE = re.compile(r"^(?P<sb>SB!\s*)?(?P<modell>.+?)\s*\((?P<ar>[^()]*(?:19|20)\d\d[^()]*)\)+\s*(?P<symb>[•●xX✕!\-–\sSB]+)$")
AVSNITT = {"belt fit": "balte", "isofix fit": "isofix"}
MARKE_LC = {m.lower(): m for m in MARKEN}


def ar(text: str):
    y = re.findall(AR, text)
    if not y:
        return None, None
    fran = int(y[0])
    till = int(y[1]) if len(y) > 1 else None
    return fran, till


def tolka_joie_rader(rader_text, marke=None, satt="isofix"):
    rader, okanda = [], []
    for rad in rader_text:
        rad = rad.strip()
        if not rad:
            continue
        if rad.lower() in MARKE_LC:
            m = MARKE_LC[rad.lower()]
            marke = NORM_MARKE.get(m, m)
            continue
        m = RAD_JOIE.match(rad)
        if not m:
            if re.search(r"\(\s*" + AR, rad):
                okanda.append(rad)
            continue
        fran, till = ar(m["ar"])
        if fran is None:
            okanda.append(rad)
            continue
        symb = [c for c in m["symb"].replace("SB", "") if c not in " \t"]
        if len(symb) < 4:
            okanda.append(rad)
            continue
        platser = [i + 1 for i, c in enumerate(symb[:7]) if c in "•●"]
        modell = m["modell"].strip()
        if not marke:
            okanda.append(rad)
            continue
        rader.append({"marke": marke, "modell": modell, "fran": fran, "till": till, "platser": platser,
                      "golvfack": bool(m["sb"]) or "!" in symb, "satt": satt})
    return rader, okanda, marke


def tolka_joie_pdf(pdf):
    """Varje sida har två spalter. Läs vänster spalt, sedan höger, och följ märkesrubrikerna."""
    alla, okanda, marke, satt = [], [], None, "isofix"
    for sida in pdf.pages:
        hela = (sida.extract_text() or "").lower()
        for rubrik, s in AVSNITT.items():
            if rubrik in hela:
                satt = s
        w = sida.width
        for x0, x1 in ((0, w / 2), (w / 2, w)):
            text = sida.crop((x0, 0, x1, sida.height)).extract_text() or ""
            r, o, marke = tolka_joie_rader(text.splitlines(), marke, satt)
            alla += r
            okanda += o
    return alla, okanda


def tolka_besafe_pdf(pdf):
    """BeSafe: tabell med märke (bara på första raden), modell, första produktionsår och godkända platser.
    Platser med * kan ha förvaringsfack i golvet. Ett slutår finns inte, så en modells rad gäller fram
    till året då nästa rad för samma modell börjar."""
    rader, okanda, marke = [], [], None
    for sida in pdf.pages:
        for tab in sida.extract_tables():
            for r in tab:
                if not r or len(r) < 4 or (r[0] or "").startswith("Car manufacturer"):
                    continue
                m, modell, ar_, pl = [(x or "").replace("\n", " ").strip() for x in r[:4]]
                if m:
                    marke = NORM_MARKE.get(m, m)
                if not (marke and modell and re.fullmatch(AR, ar_)):
                    if any(r):
                        okanda.append(" | ".join(x or "" for x in r))
                    continue
                platser = sorted({int(x) for x in re.findall(r"\d", pl)})
                modell = re.sub(r"^([A-Z]{1,3}) (\d{2,3})\b", r"\1\2", modell)  # "XC 60" -> "XC60"
                rader.append({"marke": marke, "modell": modell, "fran": int(ar_), "till": None, "platser": platser,
                              "golvfack": "*" in pl, "satt": "isofix"})
    grupper = {}
    for b in rader:
        grupper.setdefault((b["marke"], b["modell"].lower()), []).append(b)
    for g in grupper.values():
        g.sort(key=lambda b: b["fran"])
        for a, b in zip(g, g[1:]):
            a["till"] = b["fran"]
    return rader, okanda


def besafe_aktuell(L):
    """Slår upp aktuell billista på BeSafes produktsida (samma JSON som sidan själv laddar)."""
    url = "https://www.besafe.com" + L["sida"] + "?json=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (passar-det bilistor)", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode("utf-8", "replace")
        hit = re.findall(r"/[0-9a-f]{6}/globalassets/[^\"\\]*" + re.escape(L["monster"]) + r"[^\"\\]*\.pdf", t)
        if hit:
            print("BeSafe aktuell fil:", hit[0])
            return "https://www.besafe.com" + hit[0]
    except Exception as e:  # noqa: BLE001
        print("kunde inte slå upp BeSafe-sidan", L["sida"], e)
    return None


# Klippans bild: 1 = fram, 4 = bak vänster, 3 = bak mitten, 2 = bak höger, 6/5 = tredje raden vänster/höger.
KLIPPAN_PLATS = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 7}


def tolka_klippan_pdf(pdf, spalter=None):
    """Klippans listor: märkesrubrik på egen rad, sedan 'modell 1, 2, 4'. Inga årsmodeller anges.
    spalter: lista av (namn, x_fran, x_till) för sifferkolumner, t.ex. ISOFIX och trepunktsbälte."""
    rader, okanda = [], []
    for pg in pdf.pages:
        ws = pg.extract_words()
        halv = pg.width / 2
        # Tvåspaltiga sidor (Opti129): märke/modell börjar i båda halvorna.
        tva = not spalter and any(w["x0"] > halv * 1.0 and w["text"].lower() in MARKE_LC for w in ws)
        for sida in ((0, halv), (halv, pg.width)) if tva else ((0, pg.width),):
            linjer = {}
            for w in ws:
                if sida[0] <= w["x0"] < sida[1]:
                    linjer.setdefault(round(w["top"] / 3), []).append(w)
            marke = None
            for k in sorted(linjer):
                lw = sorted(linjer[k], key=lambda w: w["x0"])
                ord_ = [w for w in lw if not re.fullmatch(r",?[1-7]?,?", w["text"])]
                tal = [w for w in lw if re.fullmatch(r",?[1-7],?", w["text"])]
                namn = " ".join(w["text"] for w in ord_).strip()
                if not tal:
                    if namn.lower() in MARKE_LC:
                        m = MARKE_LC[namn.lower()]
                        marke = NORM_MARKE.get(m, m)
                    continue
                if not marke or not namn:
                    okanda.append(namn)
                    continue
                grupper = ([(None, tal)] if not spalter else
                           [(n, [w for w in tal if a <= w["x0"] < b]) for n, a, b in spalter])
                if not spalter:
                    grupper = [("trepunktsbälte", tal)]
                for satt, ts in grupper:
                    pl = sorted({KLIPPAN_PLATS[int(w["text"].strip(","))] for w in ts})
                    if pl:
                        r = {"marke": marke, "modell": namn, "fran": None, "till": None, "platser": pl,
                             "golvfack": False, "satt": "balte" if satt == "trepunktsbälte" else "isofix"}
                        if spalter:
                            r["anm"] = satt
                        rader.append(r)
    return rader, okanda


# Recaro Child Safety: samma JSON som rutan "Fahrzeugkompatibilität" på recaro-childsafety.com läser.
# Platser enligt deras bild: 1 = fram, 2/4 = bak ytter, 3 = bak mitten, 5/7 = tredje raden ytter, 6 = mitten.
RECARO_URL = "https://www.recaro-childsafety.com/cdn/shop/t/3/assets/hierarchical_json_structure.json"
RECARO_KALLA = "https://www.recaro-childsafety.com/pages/fahrzeugkompatibilitat"
RECARO_KAROSS = {"Fließheck": "Halvkombi", "Limousine": "Sedan", "Kombi": "Kombi", "SUV": "SUV", "Cabrio": "Cabriolet",
                 "Crossover": "Crossover", "Van": "Van", "Mehrzweckfahrzeug": "MPV", "Pickup": "Pickup",
                 "SUV-Coupe": "SUV Coupé"}


def recaro_baser() -> dict:
    req = urllib.request.Request(RECARO_URL, headers={"User-Agent": "Mozilla/5.0 (passar-det bilistor)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        print("KUNDE INTE HÄMTA Recaro", e)
        return {}
    (UT / "ra" / "recaro.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    baser = {f"Recaro {p}": {"marke": "Recaro", "kalla": RECARO_KALLA, "typ": "bilbarnstol", "bilar": []}
             for p in d.get("products", [])}
    for b in d.get("brands", []):
        mk = NORM_MARKE.get(b["name"], {"FIAT": "Fiat", "Citroen": "Citroën", "Rolls Royce": "Rolls-Royce"}.get(b["name"], b["name"]))
        for m in b.get("models", []):
            for t in m.get("types", []):
                kar = t.get("name", "")
                kar = "Coupé" if kar.startswith("Coup") else RECARO_KAROSS.get(kar, "")
                modell = (m["name"].strip() + (" " + kar if kar else "")).strip()
                for y in t.get("years", []):
                    fran, till = ar(y.get("name", ""))
                    for prod, pl in (y.get("compatibility") or {}).items():
                        platser = sorted({int(x) for x in re.findall(r"[1-7]", pl or "")})
                        if fran and platser and f"Recaro {prod}" in baser:
                            baser[f"Recaro {prod}"]["bilar"].append([mk, modell, fran, till, platser, 0])
    for k, v in baser.items():
        print(k, len(v["bilar"]), "bilar")
    return {k: v for k, v in baser.items() if v["bilar"]}


# Swandoo: listan ligger inbäddad i sidan "Car Seat Compatibility List" på swandoo.com (JSON i sidans skript).
# Varje stol har sju koder i platsordning 1-7 (1 = fram, 2/4 = bak ytter, 3 = bak mitten, 5-7 = tredje raden).
# Första tecknet: 1 = passar, 0 = passar inte. Bokstaven pekar på tillverkarens anmärkning.
SWANDOO_URL = "https://swandoo.com/pages/car-seat-compatibility-list"
SWANDOO_STOLAR = {"Albert": ("Swandoo Albert", None), "Marie": ("Swandoo Marie", "bilbarnstol"),
                  "Charlie": ("Swandoo Charlie", "bilbarnstol")}
SWANDOO_ANM = {
    "a": "kräver ISOFIX-fästen", "c": "var noga med att ISOFIX-fästet sitter rätt", "e": "framsätet är svårare att justera",
    "f": "se manualen för hur ISOFIX-fästena nås", "h": "passar inte bilar med förvaringsfack i golvet",
    "i": "se manualen", "j": "bara med utfyllnadsbit i golvfacket", "l": "skjut fram framsätet så långt det går",
    "m": "bara under 1,35 m", "n": "utan ISOFIX bara med trepunktsbälte", "r": "monteras med trepunktsbälte",
    "I": "förvaringsfack i golvet, kolla bilens instruktionsbok om stödben", "J": "stolen kan inte vridas i den här bilen",
    "K": "brant bilsäte, kan bli mindre bekvämt för barnet",
    "L": "svårt att lossa ISOFIX, armstödet tar plats (se manualen)",
    "M": "monteras med trepunktsbälte; svårt att lossa ISOFIX, armstödet tar plats (se manualen)",
}
FACELIFT = re.compile(r"After (\d{4}) Facelift")


def swandoo_baser():
    req = urllib.request.Request(SWANDOO_URL, headers={"User-Agent": "Mozilla/5.0 (passar-det bilistor)"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            html = r.read().decode("utf-8", "replace")
        i = html.index('"brands"')
        d, _ = json.JSONDecoder().raw_decode(html[html.rindex("{", 0, i):])
    except Exception as e:  # noqa: BLE001
        print("KUNDE INTE HÄMTA Swandoo", e)
        return {}, {}
    (UT / "ra" / "swandoo.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    tips = d.get("tooltips", {})
    baser = {namn: {"marke": "Swandoo", "kalla": SWANDOO_URL, "bilar": [], **({"typ": typ} if typ else {})}
             for namn, typ in SWANDOO_STOLAR.values()}
    for b in d.get("brands", []):
        mk = b["Name"].strip()
        mk = {"Opel / Vauxhall": "Opel", "Citroen": "Citroën"}.get(mk, NORM_MARKE.get(mk, mk))
        for m in b.get("Models", []):
            modell = re.sub(r",\s*", " ", m["Name"]).replace("Van/Minibus", "Van").strip()
            for y in m.get("Years", []):
                fran, till = ar(y.get("Name", ""))
                if not fran:
                    continue
                for nyckel, (namn, _) in SWANDOO_STOLAR.items():
                    koder = y.get(nyckel) or []
                    platser, anm = [], {}
                    for pos, kod in enumerate(koder[:7], start=1):
                        if not kod.startswith("1"):
                            continue
                        platser.append(pos)
                        bokstav = kod[1:2]
                        if bokstav and bokstav != "Z":
                            fl = FACELIFT.search(tips.get(bokstav, ""))
                            txt = SWANDOO_ANM.get(bokstav) or (f"efter faceliften {fl.group(1)}" if fl else "")
                            if fl and "1.35" in tips.get(bokstav, ""):
                                txt += ", bara under 1,35 m"
                            if txt:
                                anm.setdefault(txt, []).append(pos)
                    if platser:
                        rad = [mk, modell, fran, till, platser, 0]
                        if anm:
                            rad.append("; ".join(f"plats {', '.join(map(str, p))}: {t}" for t, p in anm.items()))
                        baser[namn]["bilar"].append(rad)
    for k, v in baser.items():
        print(k, len(v["bilar"]), "bilar")
    return {k: v for k, v in baser.items() if v["bilar"]}, {"Swandoo Albert": ["Swandoo Albert"]}


def main():
    resultat = {"om": "Officiella bilistor från tillverkarna. Plats 1 = framsätet bredvid föraren, 2 = bak vänster, "
                      "3 = bak mitten, 4 = bak höger (enligt tillverkarens bild i listan).",
                "hamtad": date.today().isoformat(), "baser": {}}
    for L in LISTOR:
        if L.get("sida"):
            L["url"] = besafe_aktuell(L) or L["url"]
        fil = UT / "ra" / f"{L['id']}.pdf"
        req = urllib.request.Request(L["url"], headers={"User-Agent": "Mozilla/5.0 (passar-det bilistor)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                fil.write_bytes(r.read())
        except Exception as e:  # noqa: BLE001
            print("KUNDE INTE HÄMTA", L["id"], e)
            continue
        with pdfplumber.open(fil) as pdf:
            text = "\n".join((p.extract_text() or "") for p in pdf.pages)
            if L["format"] == "klippan":
                rader, okanda = tolka_klippan_pdf(pdf, L.get("spalter"))
            elif L["format"] == "inspektera":
                (UT / "ra" / f"{L['id']}.tabeller.json").write_text(json.dumps(
                    [t for p in pdf.pages[:4] for t in p.extract_tables()], ensure_ascii=False, indent=0), encoding="utf-8")
                rader, okanda = [], []
            else:
                rader, okanda = tolka_joie_pdf(pdf) if L["format"] == "joie" else tolka_besafe_pdf(pdf)
            if L["format"] == "besafe":
                # Spara tabellerna så att tolkningen kan skrivas mot verklig struktur.
                (UT / "ra" / f"{L['id']}.tabeller.json").write_text(json.dumps(
                    [t for p in pdf.pages[:6] for t in p.extract_tables()], ensure_ascii=False, indent=0), encoding="utf-8")
        (UT / "ra" / f"{L['id']}.txt").write_text(text, encoding="utf-8")
        resultat["baser"][L["bas"]] = {"marke": L["marke"], "kalla": L["url"], "bilar": rader,
                                      **({"typ": L["typ"]} if L.get("typ") else {})}
        print(f"{L['id']}: {len(rader)} bilar, {len(okanda)} rader utan känt märke")
        for o in okanda[:25]:
            print("   ej tolkad:", o)
    (UT / "bilar.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=1), encoding="utf-8")
    # Kompakt version till sajten: bara ISOFIX-basens rader. [märke, modell, från, till, platser, golvfack]
    kompakt = {"hamtad": resultat["hamtad"], "baser": {}}
    for bas, v in resultat["baser"].items():
        sedda, rader = set(), []
        for b in v["bilar"]:
            if b.get("satt", "isofix") != "isofix" and not v.get("typ"):
                continue
            rad = [b["marke"], b["modell"], b["fran"], b["till"], b["platser"], 1 if b["golvfack"] else 0]
            if b.get("anm"):
                rad.append(b["anm"])
            k = json.dumps(rad, ensure_ascii=False)
            if k not in sedda:
                sedda.add(k)
                rader.append(rad)
        kompakt["baser"][bas] = {"marke": v["marke"], "kalla": v["kalla"], "bilar": rader,
                                 **({"typ": v["typ"]} if v.get("typ") else {})}
    # Britax hämtas av scripts/hamta_britax.py till britax.json (samma kompakta format).
    bx = UT / "britax.json"
    if bx.exists():
        import ast
        fix = {"Make": None, "Ssangyong": "SsangYong", "Mercedes-maybach": "Mercedes-Maybach", "Rolls Royce": "Rolls-Royce"}
        for bas, v in json.loads(bx.read_text(encoding="utf-8"))["baser"].items():
            rader = []
            for r in v["bilar"]:
                r[0] = fix.get(r[0], r[0])
                # Britax visar bara bilar de har testat basen i. Utan godkänd plats tar vi inte med bilen,
                # så sajten säger "finns inte på listan" i stället för att påstå att den inte passar.
                if not r[0] or not r[4]:
                    continue
                if len(r) > 6 and str(r[6]).startswith("{"):
                    try:
                        r[6] = "; ".join(sorted(set(ast.literal_eval(r[6]).values())))
                    except Exception:  # noqa: BLE001
                        r = r[:6]
                rader.append(r)
            kompakt["baser"][bas] = {**v, "bilar": rader}
    # Maxi-Cosi hämtas av scripts/hamta_maxicosi.py: egna baser och koppling babyskydd -> baser.
    for mx in (UT / "maxicosi.json", UT / "axkid.json", UT / "cybex.json"):
        if not mx.exists():
            continue
        d = json.loads(mx.read_text(encoding="utf-8"))
        kompakt["baser"].update(d.get("baser", {}))
        kompakt.setdefault("skydd", {}).update(d.get("skydd", {}))
    kompakt["baser"].update(recaro_baser())
    sw, sw_skydd = swandoo_baser()
    kompakt["baser"].update(sw)
    if "Swandoo Albert" in sw:
        kompakt.setdefault("skydd", {}).update(sw_skydd)
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from bilformat import packa
    (UT / "site_bilar.json").write_text(json.dumps(packa(kompakt), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
