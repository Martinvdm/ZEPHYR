### Plan tegen werkelijkheid: verwacht tegenover gemeten per verbruiker
- *Plan tegen werkelijkheid* (`plan_check`, ook in de diagnose) heeft per dag `consumers`: per verbruiker op buitentemperatuur (`id`, `kind`) de verwachting voor die dag (de laatste voorspelling vóór het einde van de dag), wat de tellers maten, het verschil en de graaddagen. Het gemeten verbruik komt 's nachts binnen, dus vanaf de dag erna.
- Het overzicht over meerdere dagen heeft `consumers`: per verbruiker het aantal dagen met beide waarden, de totalen, het verschil en de gemiddelde afwijking per dag.
- De regel *gisteren x verwacht, y gemeten* in de instellingen stond al in `settings/get` (`learned.yesterday_expected`, `learned.yesterday_measured`).
