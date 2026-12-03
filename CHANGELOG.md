# Changelog

## 0.6.1

### Added

- **Payback over time.** A new chart shows, for the option shown in each strategy, its value year by year: minus the investment at year 0, rising with the savings, up to its lifetime. Where a line crosses 0 the battery has paid for itself (marked), and where it ends is the net present value. The lifetime is a dashed line.

### Changed

- The chart by size or expansion starts at 0: no battery, or nothing added, saves nothing and costs nothing. Its payback tab is replaced by the new chart; the table still lists the payback time of every size.
- Every chart's y axis says its unit: kr, kr/year or kWh.
- With a battery already, the energy chart shows two bars per month: the battery you have, and the whole battery after the expansion. Before, it showed only the whole battery, next to savings that count only the expansion.
- With a battery already, "Cycles per year" is labelled "(whole battery)".
- The sell fee's help text now says what it is in Denmark: you are paid the spot price without VAT, minus a fee per kWh to whoever buys the power, typically 0.01–0.05 kr/kWh. Its default is 0.03 kr/kWh (was 0.05).

## 0.6.0

### Changed

- **A restart no longer calculates while Home Assistant starts.** The last result is saved and shown at once after a restart. If it is less than a day old and was made with the same settings and version, it is kept until the daily update. Otherwise the calculation waits until Home Assistant has started.
- **The calculation is about three times faster**, with the same results. What every battery size has in common (the planning windows, the ranked charge and discharge pairs, the months) is worked out once, and a size the capacity never limited is not planned again for larger sizes.

## 0.5.1

### Fixed

- The line at the top of the panel (data period, current battery, last calculation) was squeezed into a small circle in the top-left corner. The ⓘ buttons from 0.5.0 shared its CSS class name.

## 0.5.0

### Added

- **An ⓘ by every field in the panel's assumptions.** It opens a full explanation of the field: what it means, typical values, and when it is used. The texts are in Danish and English and follow your language.
- **Fields that are not used are dimmed**, with a note saying why. With a battery (an expansion), the system price and its battery size are ignored; without one (a new system), the expansion cost is. The dimming follows the existing-battery field as you type.

### Changed

- The short help text that appeared under a field on focus is replaced by the ⓘ.

## 0.4.0

### Fixed

- **Units.** Energy statistics in Wh or MWh were read as kWh, and prices per MWh as prices per kWh: 1000 times off. Energy is now always read in kWh, and prices in kr, DKK or øre per Wh, kWh or MWh are turned into kr/kWh.
  - A price in euro or another currency stops the calculation with a clear message instead of giving wrong numbers. Such prices are no longer offered in the setup.
  - The price list no longer offers sensors such as g/kWh or km/kWh.

### Added

- **Suggestions from the Energy dashboard.** The setup fills in the grid meter, solar and price sensors from Home Assistant's Energy dashboard and lists them first, marked ★. A home with a battery gets the inverter as source.
- **A check of your data** after the prices: hours found, the period, average buy and sell price, and energy bought and sold per day. Warnings for a buy price without taxes, swapped prices, no solar, less than a year of history, or many gaps. Missing statistics, too little history, or a price in euro keep you on the prices page with an explanation.
- **README guide:** which statistics to pick for ElOverblik, a meter reader, or an inverter; how to make a kWh counter from a power sensor; and which prices to use.

## 0.3.0

### Added

- **Change the assumptions in the panel.** A new *Forudsætninger* (Assumptions) section lists the battery, inverter, prices, lifetime, interest and sizes to try. **Save and calculate** stores them and calculates again; the last result stays on screen until the new one is ready.
  - Labels, help texts and limits are the same as in the setup, in your language.
  - Values are checked as you type, and decimal commas work.
  - Only an administrator can save; others see the values read-only.
- Websocket commands `battery_sizer/settings` and `battery_sizer/update_settings` (admin only).

## 0.2.0

### Added

- **Panel with charts** in the sidebar (*Batteri-beregner*):
  - a card per strategy with the verdict and the key numbers
  - net present value, savings and payback by size, with the lifetime marked
  - savings per month of a typical year
  - energy through the battery per month (to the home, sold, charged from the grid)
  - a table of every size, and a **Calculate again** button
- Danish and English, follows the Home Assistant theme (light and dark), works on a phone. No external libraries, so it works offline.
- Websocket command `battery_sizer/results` with the full result, including the month-by-month figures.

## 0.1.2

### Changed

- **No more "Unknown" when nothing pays off.** The recommended size (or expansion) still shows 0 kWh, but savings, payback and net present value now show the numbers for the closest option tried (the one with the highest net present value). Its size is in the `candidate_kwh` attribute.
- Payback is shown even when it is longer than the battery's lifetime. The payback sensor's `within_lifetime` attribute says whether it pays back in time.

### Added

- A **verdict** sensor per strategy: *Pays off*, *Does not pay off* or *No gain*.

## 0.1.1

### Fixed

- **Blank setup page.** After choosing a data source, the **Energy statistics** page showed only its title and **Submit**. The frontend did not render Home Assistant's statistic picker inside the setup dialog. The energy and price fields are now drop-downs filled from the recorder:
  - Energy fields list cumulative kWh statistics, ElOverblik's external statistics included.
  - Price fields list statistics per kWh.
  - A statistic id can still be typed in.

### Changed

- The README is in Danish and English, Danish first.

## 0.1.0

- First release:
  - The calculation engine.
  - Setup and options with typed-in prices.
  - Three strategies: own consumption, solar and sale, and trading.
  - Expansion of an existing battery.
  - Sensors with the recommended size, savings, payback and net present value.
