# Batteri-beregner (DK)

**[Dansk](#dansk) · [English](#english)**

## Dansk

Home Assistant-integration, der anbefaler en batteristørrelse til dit hus ud fra din egen time-for-time-historik og danske elpriser. Har du allerede et batteri, regner den på, om en udvidelse betaler sig. Alt kommer fra sensorer og langtidsstatistik, der allerede findes i Home Assistant. Der kaldes ingen eksterne tjenester.

> **Status:** integrationen (opsætning, beregning, sensorer og panel med grafer) virker og er testet. En app (add-on) kommer måske senere.

### Installer med HACS

1. I HACS: vælg **Custom repositories**, og tilføj `https://github.com/keldbroe/ha-battery-sizer` som **Integration**.
2. Download **Batteri-beregner (DK)**, og genstart Home Assistant.
3. Gå til **Indstillinger → Enheder & tjenester → Tilføj integration → Batteri-beregner (DK)**.

### Opsætning

Opsætningen har seks korte sider. Alt kan ændres bagefter under **Konfigurer**, og tallene også direkte i panelet.

Har du sat **Energi-dashboardet** op, udfylder opsætningen selv elmåler, solceller og priser derfra. De står øverst i listerne, markeret med ★. Se [Hvilke statistikker skal jeg vælge?](#hvilke-statistikker-skal-jeg-vælge) hvis du er i tvivl.

1. **Datakilde.**
   - **Inverter:** husets forbrug og solproduktionen. Vælg den, hvis du allerede har et batteri, fordi elmåleren viser det, dit nuværende batteri allerede gør.
   - **Elmåler:** købt og solgt, for eksempel fra ElOverblik.
2. **Energistatistik.** Vælges i en liste over alle energistatistikker i Wh, kWh eller MWh. Ekstern statistik som `eloverblik_dk:energy_…` er med.
3. **Priser.**
   - **Købspris:** med alt inkluderet, for eksempel Energi Data Service.
   - **Salgspris:** spotprisen, for eksempel Nord Pool.
   - **Fradrag ved salg:** det dit elselskab og nettet beholder pr. solgt kWh.
   - Priser i kr, DKK eller øre pr. kWh eller MWh regnes om. Priser i euro kan ikke bruges.
4. **Tjek af data.** Historikken hentes, og du ser hvor mange timer der er, perioden, gennemsnitsprisen for køb og salg og hvor meget der købes og sælges pr. dag. Ser noget forkert ud, får du en advarsel, for eksempel hvis købsprisen er uden afgifter, eller hvis priserne er byttet om.
5. **Batteri og inverter.**
   - **Nuværende batteri:** 0 hvis du ikke har et. Ellers regner beregneren på en udvidelse.
   - **Inverterens effekt**, **brugbar kapacitet**, **virkningsgrad** og **hovedsikringens grænse**.
6. **Priser og levetid.**
   - **Batteripris** pr. kWh.
   - **Anlægspris inkl. batteri** og den batteristørrelse, prisen indeholder.
   - **Udvidelsesomkostning.**
   - **Levetid** i år og cyklusser, og en **rente**.
   - Hvilke **størrelser** der prøves, og hvor meget **historik** der bruges.

Beregningen kører i baggrunden efter opsætning, én gang i døgnet, efter hver ændring, og når du trykker **Beregn igen** eller kalder handlingen `battery_sizer.calculate`. Den kræver mindst 30 dage, hvor der er både energi og priser.

Resultatet gemmes, så sensorerne viser det med det samme efter en genstart. Er det under et døgn gammelt og lavet med de samme indstillinger, regnes der ikke igen ved opstart. Ellers venter beregningen, til Home Assistant er startet, så den ikke forsinker opstarten.

### Hvilke statistikker skal jeg vælge?

Beregneren bruger Home Assistants **langtidsstatistik**, time for time. En sensor er kun med, hvis den har en tilstandsklasse (`total`, `total_increasing` eller `measurement`), og den har kun historik fra den dag, den blev oprettet. Jo mere historik, jo bedre. Et helt år giver både sommer og vinter.

**Energi: vælg én af to måder**

| Du har | Datakilde | Vælg |
| --- | --- | --- |
| ElOverblik | Elmåler | **Købt:** `eloverblik_dk:energy_…` for dit forbrugsmålepunkt. **Solgt:** det for dit produktionsmålepunkt (kun med solceller). |
| En måler på elmåleren (HAN/P1-port, Tibber Pulse, Shelly EM o.l.) | Elmåler | De to sensorer i kWh, der tæller købt og solgt op, ofte med *import*/*export* eller *consumption*/*production* i navnet. |
| En inverter med solceller (og evt. batteri) | Inverter | **Husets forbrug:** inverterens samlede forbrug i kWh (*load*, *house consumption*, *forbrug*). **Solproduktion:** den samlede produktion i kWh (*PV*, *yield*, *solar production*). |

Har du **allerede et batteri**, så vælg **Inverter**: elmåleren viser jo det, batteriet allerede gør.

**Har du kun en effekt-sensor i W?** Lav en kWh-tæller: **Indstillinger → Enheder & tjenester → Hjælpere → Opret hjælper → Integral (Riemann-sum)**. Vælg effekt-sensoren, metoden **Venstre**, præfikset **k** og tidsenheden **timer**. Tælleren har kun historik fra nu af, så vent mindst 30 dage, helst længere.

**Priser**

- **Købspris:** prisen med *alt*: spotpris, elselskabets tillæg, nettarif, elafgift og moms. **Energi Data Service** (`sensor.energi_data_service`) kan vise den, når tarifferne er sat op. Tjek at den ligner din elregning, typisk 1,5 til 5 kr/kWh. Er det kun spotprisen, bliver besparelsen alt for lav, og tjek-siden advarer dig.
- **Salgspris:** spotprisen **uden moms**, for eksempel **Nord Pool** i DKK pr. kWh. Står din pris i euro, så skift den til DKK i Nord Pool-integrationen.
- **Fradrag ved salg:** se din afregning. Typisk 0,02 til 0,10 kr/kWh.

**Tjek-siden** viser bagefter, om tallene giver mening. Ser noget forkert ud, så luk dialogen og start forfra med andre statistikker.

### Sensorer

For hver strategi (eget forbrug, sol og salg, handel):

| Sensor | Viser |
| --- | --- |
| Konklusion | *Betaler sig*, *Betaler sig ikke* eller *Ingen gevinst* |
| Anbefalet batteri / anbefalet udvidelse | kWh. 0 når ingen størrelse betaler sig. Attributten `sizes` viser alle størrelser, der er prøvet, med besparelse, investering, tilbagebetalingstid, nutidsværdi og cyklusser. |
| Besparelse pr. år | kr pr. år for den anbefalede størrelse, eller den ekstra besparelse ved udvidelsen. Betaler intet sig, vises tallet for det bedste bud (attributten `candidate_kwh`). |
| Tilbagebetalingstid | År. Vises også, når den er længere end levetiden (attributten `within_lifetime`). |
| Nutidsværdi | kr over levetiden |

**Seneste beregning** (diagnostik) viser hvornår beregningen kørte, hvor mange timer den brugte, og fejlen hvis en kørsel fejlede.

### Panel med grafer

Integrationen tilføjer **Batteri-beregner** i sidepanelet. Det viser:

- et kort pr. strategi med konklusion, størrelse, besparelse, tilbagebetalingstid og nutidsværdi
- nutidsværdi, besparelse og tilbagebetalingstid efter batteristørrelse (eller udvidelse), med levetiden som stiplet linje
- besparelsen pr. måned i et typisk år
- energien gennem batteriet pr. måned: leveret til hjemmet, solgt og ladet fra nettet
- en tabel med alle størrelser

Under **Forudsætninger** kan du ændre tallene direkte i panelet: batteri og inverter, priser, levetid, rente og hvilke størrelser der prøves. **Gem og beregn** gemmer dem i integrationens indstillinger og regner igen. Kun en administrator kan gemme. Statistikkerne (energi og priser) vælges stadig under integrationens indstillinger.

Knappen **Beregn igen** kører beregningen med det samme.

### Hvad den beregner

For en række batteristørrelser simuleres hver time i din historik, og den størrelse, der betaler sig bedst, anbefales. Der er tre strategier:

| Strategi | Batteriet lader fra | Det aflader til |
| --- | --- | --- |
| **Eget forbrug** | Kun sol-overskud | Husets eget køb, de dyreste timer først |
| **Sol og salg** | Kun sol-overskud | Huset eller salg til nettet, hvad der betaler mest |
| **Handel** | Sol-overskud og nettet | Huset og salg til nettet |

- **Eget forbrug** dækker de dyreste timer først. Om vinteren, når der er lidt overskud, købes de billige timer bare fra nettet.
- **Handel** tager højde for den danske skævhed. Strøm fra nettet koster fuld pris med tariffer, afgifter og moms. Solgt strøm giver spotprisen minus et lille fradrag og ingen moms. Handel betaler sig derfor kun, når prisforskellen er stor.

### Sådan beslutter simuleringen

Morgendagens priser offentliggøres omkring kl. 13. Hver dag kl. 13 planlægger simuleringen til udgangen af næste døgn og udfører de første 24 timer.

I planen flyttes energi fra en *kilde* til et senere *forbrug*, den største gevinst først:
- **Kilder:** sol-overskud (værd sin salgspris), nettet (fuld købspris) og det, der allerede er gemt.
- **Forbrug:** husets køb (købspris) og salg (salgspris).

Hver flytning tjekkes mod effekt, brugbar kapacitet, virkningsgrad, hovedsikringen og slid på batteriet. Sliddet er batteriprisen pr. kWh delt med antal cyklusser. Det forhindrer, at batteriet bruges til en gevinst, der er mindre end sliddet.

Et typisk år er gennemsnittet af hver kalendermåned lagt sammen, så måneder, der optræder oftere i data, ikke tæller mere.

### Priser du taster ind

| Felt | Bruges til |
| --- | --- |
| **Batteripris** (kr pr. kWh) | Hver ekstra kWh, både i nyt anlæg og ved udvidelse |
| **Anlægspris inkl. batteri** (kr) og **batteristørrelse i prisen** (kWh) | Nyt anlæg. Det anlægget koster ud over batteriet, er anlægsprisen minus batteriet ved batteriprisen. Andre størrelser koster det plus deres kapacitet ved batteriprisen. |
| **Udvidelsesomkostning** (kr) | Engangsbeløb for at montere ekstra moduler på et eksisterende batteri |
| **Nuværende batteri** (kWh) | 0 for intet batteri. Ellers regner beregneren på en *udvidelse*. |

### Nyt anlæg eller udvidelse

- **Nyt anlæg:** hver størrelses investering sammenlignes med dens besparelse i forhold til intet batteri.
- **Udvidelse af et eksisterende batteri:** det nuværende batteri er allerede betalt. Kun den *ekstra* besparelse fra det større batteri tæller, holdt op mod prisen for de ekstra moduler og udvidelsesomkostningen. Udvidelsen holder lige så længe som det større batteri, i år eller cyklusser, hvad der kommer først.

  Brug inverterens forbrug og solproduktion som data. Elmålerne viser allerede effekten af det nuværende batteri, som så ville blive talt med to gange.

### Økonomi

- **Input:** priserne ovenfor, levetid i år og cyklusser (hvad der kommer først) og en rente.
- **Resultat for hver størrelse:** investering, besparelse pr. år, cyklusser pr. år, tilbagebetalingstid og nutidsværdi.
- **Anbefaling:** den størrelse eller udvidelse, der har den højeste nutidsværdi. Betaler intet sig, anbefales intet.

### Data

| Hvad | Typisk sensor |
| --- | --- |
| Købt fra og solgt til nettet | ElOverblik (`eloverblik_dk`) eller inverteren |
| Husets forbrug og solproduktion (bedst når der allerede er et batteri) | Inverteren, fx Solarman |
| Købspris med alt inkluderet | Energi Data Service |
| Spotpris til salg | Nord Pool |

## English

Home Assistant integration that recommends a home battery size from your own hourly data and Danish electricity prices. If you already have a battery, it works out whether expanding it pays off. Everything comes from sensors and long-term statistics already in Home Assistant. No external service is called.

> **Status:** the integration (setup, calculation, sensors and a panel with charts) works and is tested. An add-on may come later.

### Install with HACS

1. In HACS, choose **Custom repositories** and add `https://github.com/keldbroe/ha-battery-sizer` as an integration.
2. Download **Batteri-beregner (DK)** and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration → Batteri-beregner (DK)**.

### Set it up

Setup has six short pages. Everything can be changed later under **Configure**, and the numbers also right in the panel.

If the **Energy dashboard** is set up, the setup fills in the grid meter, solar and prices from it. They come first in the lists, marked ★. See [Which statistics do I pick?](#which-statistics-do-i-pick) if in doubt.

1. **Data source.**
   - **Inverter:** the home's load and the solar production. Use this if you already have a battery, because the grid meter shows what the existing battery does.
   - **Grid meter:** bought and sold, for example ElOverblik.
2. **Energy statistics.** Picked from a list of every energy statistic in Wh, kWh or MWh. External statistics such as `eloverblik_dk:energy_…` are included.
3. **Prices.**
   - **Buy price:** with everything included, for example Energi Data Service.
   - **Sell price:** the spot price, for example Nord Pool.
   - **Deducted on sale:** what your supplier and the grid keep per kWh sold.
   - Prices in kr, DKK or øre per kWh or MWh are converted. Prices in euro cannot be used.
4. **Check of your data.** The history is loaded, and you see how many hours there are, the period, the average buy and sell price and how much is bought and sold per day. If something looks wrong you get a warning, for example a buy price without taxes or swapped prices.
5. **Battery and inverter.**
   - **Existing battery:** 0 if none. Otherwise the calculation is about expanding it.
   - **Inverter power**, **usable capacity**, **round-trip efficiency** and the **main fuse limit**.
6. **Prices and lifetime.**
   - **Battery price** per kWh.
   - **System price incl. battery** and the battery size it includes.
   - **Expansion cost.**
   - **Lifetime** in years and cycles, and an **interest rate**.
   - Which **sizes** to try, and how much **history** to use.

The calculation runs in the background after setup, once a day, after every change, and when you press **Calculate again** or call the `battery_sizer.calculate` action. It needs at least 30 days that have both energy and prices.

The result is saved, so the sensors show it at once after a restart. If it is less than a day old and made with the same settings, nothing is calculated at startup. Otherwise the calculation waits until Home Assistant has started, so it does not slow the startup down.

### Which statistics do I pick?

The calculation uses Home Assistant's **long-term statistics**, hour by hour. A sensor is only there if it has a state class (`total`, `total_increasing` or `measurement`), and its history starts the day it was created. More history is better; a full year has both summer and winter.

**Energy: pick one of two ways**

| You have | Data source | Pick |
| --- | --- | --- |
| ElOverblik | Grid meter | **Bought:** `eloverblik_dk:energy_…` for your consumption metering point. **Sold:** the one for your production metering point (only with solar). |
| A reader on the electricity meter (HAN/P1 port, Tibber Pulse, Shelly EM and similar) | Grid meter | The two kWh sensors that count bought and sold, often with *import*/*export* or *consumption*/*production* in the name. |
| An inverter with solar (and maybe a battery) | Inverter | **Home load:** the inverter's total load in kWh (*load*, *house consumption*). **Solar production:** the total production in kWh (*PV*, *yield*, *solar production*). |

If you **already have a battery**, pick **Inverter**: the grid meter shows what that battery already does.

**Only a power sensor in W?** Make a kWh counter: **Settings → Devices & services → Helpers → Create helper → Integral (Riemann sum)**. Pick the power sensor, method **Left**, prefix **k** and time unit **hours**. The counter has history from now on, so wait at least 30 days, longer if you can.

**Prices**

- **Buy price:** the price with *everything*: spot, supplier markup, grid tariff, electricity tax and VAT. **Energi Data Service** (`sensor.energi_data_service`) can show it once its tariffs are set up. Check that it looks like your bill, usually 1.5 to 5 kr/kWh. With the spot price alone the savings come out far too low, and the check page warns you.
- **Sell price:** the spot price **without VAT**, for example **Nord Pool** in DKK per kWh. If your price is in euro, switch it to DKK in the Nord Pool integration.
- **Deducted on sale:** see your statement. Usually 0.02 to 0.10 kr/kWh.

The **check page** then shows whether the numbers make sense. If something looks wrong, close the dialog and start again with other statistics.

### Sensors

For each strategy (own consumption, solar and sale, trading):

| Sensor | Shows |
| --- | --- |
| Verdict | *Pays off*, *Does not pay off* or *No gain* |
| Recommended battery / recommended expansion | kWh. 0 when no size pays off. The `sizes` attribute lists every size tried with savings, investment, payback, net present value and cycles. |
| Savings per year | kr per year for the recommended size, or the extra savings from the expansion. When nothing pays off, the closest option's number (the `candidate_kwh` attribute). |
| Payback time | Years. Also shown when longer than the lifetime (the `within_lifetime` attribute). |
| Net present value | kr over the lifetime |

**Last calculation** (diagnostic) shows when the calculation ran, how many hours it used, and the error if a run failed.

### Panel with charts

The integration adds **Batteri-beregner** to the sidebar. It shows:

- a card per strategy with verdict, size, savings, payback and net present value
- net present value, savings and payback by battery size (or expansion), with the lifetime as a dashed line
- the savings per month of a typical year
- the energy through the battery per month: delivered to the home, sold, and charged from the grid
- a table of every size

Under **Assumptions** you can change the numbers right in the panel: battery and inverter, prices, lifetime, interest, and which sizes to try. **Save and calculate** stores them in the integration's settings and calculates again. Only an administrator can save. The statistics (energy and prices) are still picked in the integration's settings.

The **Calculate again** button runs the calculation right away.

### What it calculates

For a range of battery sizes, every hour of your history is simulated, and the size that pays best is recommended. There are three strategies:

| Strategy | The battery charges from | It discharges to |
| --- | --- | --- |
| **Own consumption** | Solar surplus only | The home's own purchases, most expensive hours first |
| **Solar and sale** | Solar surplus only | The home, or sale to the grid, whichever pays more |
| **Trading** | Solar surplus and the grid | The home and sale to the grid |

- **Own consumption** covers the most expensive hours first. In winter, when there is little surplus, the cheap hours are simply bought from the grid.
- **Trading** reflects the Danish asymmetry. Power from the grid costs the full price, with tariffs, taxes and VAT. Power sold earns the spot price minus a small fee and has no VAT. Trading therefore only pays off when the spread is large.

### How the simulation decides

Day-ahead prices for tomorrow are published around 13:00. Every day at 13:00 the simulation plans until the end of the next day and carries out the first 24 hours.

Within that plan, energy is moved from a *source* to a later *sink*, best gain first:
- **Sources:** solar surplus (worth its sell price), the grid (full buy price), and what is already stored.
- **Sinks:** the home's purchases (buy price) and sale (sell price).

Each move is checked against power, usable capacity, round-trip efficiency, the main fuse and battery wear. Wear is the price per kWh divided by the cycle life. It stops the battery from cycling for less than it wears.

A typical year averages each calendar month and adds the twelve, so months that appear more often in the data do not count more.

### Prices you type in

| Field | Used for |
| --- | --- |
| **Battery price** (kr per kWh) | Every extra kWh, in a new system or an expansion |
| **System price incl. battery** (kr) and **its battery size** (kWh) | A new system. What it costs besides its battery is the system price minus that battery at the battery price. Other sizes cost that plus their capacity at the battery price. |
| **Expansion cost** (kr) | A one-off cost for fitting extra modules to an existing battery |
| **Existing battery** (kWh) | 0 for no battery. Otherwise the calculation is about an *expansion*. |

### New system or expansion

- **New system:** each size's investment is compared with its savings against no battery.
- **Expansion of an existing battery:** the existing battery is already paid for. Only the *extra* savings from the larger battery count, against the price of the extra modules and the expansion cost. The expansion lasts as long as the larger battery, by years or cycles, whichever ends first.

  Use the inverter's home load and solar production as data. The grid meters already show the effect of the existing battery, which would then be counted twice.

### Economics

- **Inputs:** the prices above, lifetime in years and cycles (whichever comes first), and a discount rate.
- **Outputs per size:** investment, annual savings, cycles per year, payback time and net present value.
- **Recommendation:** the size, or the expansion, with the highest net present value. Nothing is recommended if nothing pays off.

### Data

| What | Typical sensor |
| --- | --- |
| Bought from and sold to the grid | ElOverblik (`eloverblik_dk`) or the inverter |
| Home load and solar production (best when a battery already exists) | The inverter, e.g. Solarman |
| Buy price with everything included | Energi Data Service |
| Spot price for selling | Nord Pool |

## Development / Udvikling

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
```

The engine in `custom_components/battery_sizer/engine/` has no Home Assistant imports. The add-on will use it too.

## License / Licens

MIT. Se / see [LICENSE](LICENSE).
