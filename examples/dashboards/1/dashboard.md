Level: 1 (Eenvoudig)
Served: examples/dashboards/1/index.html

De prompt: "/forge-design dashboard: ik ben bakker en wil 's ochtends om half zes in één oogopslag zien wat er vandaag besteld is en wat ik moet bakken. Simpel graag."

## Audience

- Wie: de bakker, alleen, om 05:30 aan de werkbank, op een tablet of telefoon.
- Moment: één blik voor het bakken begint, en tussendoor nog eens.
- Beslissingen: wat eerst de oven in, hoeveel broden, of er extra handen nodig zijn voor het afhalen.
- Scherm: nieuw.

## Numbers

| number | definition | source | unit | period | compared with | form |
| --- | --- | --- | --- | --- | --- | --- |
| Bestellingen vandaag | bestellingen met afhaaldatum vandaag, geannuleerd niet meegeteld | seed: `orders` met pickup_date = vandaag | bestellingen | vandaag | vorige woensdag | tegel |
| Broden te bakken | som van de broden in die bestellingen plus de vaste winkelvoorraad | seed: `order_lines` + `shop_stock` | broden | vandaag | - | tegel + tabel |
| Afhalen vóór 10:00 | bestellingen met een afhaaltijd vóór 10:00 | seed: `orders.pickup_time` | bestellingen | vandaag | van het totaal | tegel |
| Omzet vandaag | som van de bestellingen, btw inbegrepen | seed: `orders.total` | EUR | vandaag | vorige woensdag | tegel |
| Afhalen per uur | bestellingen per afhaaluur, 06 tot 17 | seed: `orders.pickup_time` | bestellingen | vandaag | - | kolommen |

## Charts

- Afhalen per uur: kolommen, want het zijn aparte uren en de bakker zoekt de piek.
- Wat te bakken: een tabel, gesorteerd op klaar-tijd, want het is een lijst om af te werken.
- Geen grafiek voor de vier tegels: één getal per vraag.

## Built

| item | where | how |
| --- | --- | --- |
| numbers | examples/dashboards/1/index.html:47 | vier tegels met het verschil in woorden |
| chart | examples/dashboards/1/index.html:79 | kolommen per uur, ../shared/charts.js |
| table | examples/dashboards/1/index.html:62 | wat te bakken, op klaar-tijd |

## Checks

- dashcheck.py --level 1: exit 0, 5 numbers
- dashbuilt.py --level 1: exit 0
- uxcheck.py --fail-on low: 0 findings
