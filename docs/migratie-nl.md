# Overstappen naar ZEPHYR: oude entiteiten en hun vervanger

[English](migration-en.md)

Voor wie de Zendure-pakketten van Gielz en/of de Forecasting-fork gebruikte. ZEPHYR leest de sets zelf uit en heeft eigen entiteiten met nieuwe namen (B3). Dashboards en automations die de oude namen gebruiken, zet je met deze tabel om.

- **Per set** staat `set_1`, `set_2`, … in de naam (de nummering van de sets in ZEPHYR).
- **Teken:** accuvermogen **+ = laden, − = leveren**, net **+ = afname**, net als in de oude pakketten.
- Wat hieronder *instelling* heet, staat in het paneel van ZEPHYR (**Instellingen**) en in *Instellingen → Apparaten en diensten → ZEPHYR → Configureren*; daar hoort geen entiteit bij.
- Gebruikt een instelling van ZEPHYR nog een Gielz-entiteit, dan meldt ZEPHYR dat met een reparatiemelding en noemt hij de vervanger.

## Modus en sturing
| Oud | ZEPHYR |
|---|---|
| `input_select.zendure_2400_ac_modus_selecteren` | `select.zephyr_mode` (Standby, Nul op de meter, Dynamische Forecasting, Snel opladen, Snel ontladen) |
| `sensor.zendure_2400_ac_modus` (status van de set) | `sensor.zephyr_set_1_status` |
| `sensor.zendure_2400_ac_vermogen_aansturing` | `sensor.zephyr_power` (zelfde teken) |
| `sensor.zendure_2400_ac_ingesteld_oplaadvermogen`, `…_ingesteld_ontlaadvermogen` | `sensor.zephyr_set_1_setpoint` (+ laden, − leveren); totaal `sensor.zephyr_setpoint` |
| `sensor.p1_aansturing_vermogen` | `sensor.zephyr_grid_power` (standaard uit; zet hem aan) |
| — | `switch.zephyr_control`: live sturen aan/uit (uit = schaduwmodus, rekent alleen mee) |

## Accu
| Oud | ZEPHYR |
|---|---|
| `sensor.zendure_2400_ac_laadpercentage` | `sensor.zephyr_state_of_charge`; per set `sensor.zephyr_set_1_state_of_charge` |
| `sensor.zendure_2400_ac_totale_capaciteit` | `sensor.zephyr_capacity`; per set `sensor.zephyr_set_1_capacity` |
| — | `sensor.zephyr_energy_stored` (kWh in de accu) |
| `sensor.zendure_2400_ac_minimale_laadpercentage`, `…_maximale_laadpercentage` | instelling *Accu en grenzen*; wat op de set staat: `sensor.zephyr_set_1_device_min_soc`, `…_device_max_soc` (diagnostisch) |
| `input_number.zendure_2400_ac_max_oplaadvermogen`, `…_max_ontlaadvermogen` | instelling *Accu en grenzen* |
| `sensor.zendure_2400_ac_vermogen_naar_huis` | `sensor.zephyr_discharge_power`; per set `sensor.zephyr_set_1_discharge_power` |
| `sensor.zendure_2400_ac_vermogen_van_huis` | `sensor.zephyr_charge_power`; per set `sensor.zephyr_set_1_charge_power` |
| `sensor.zendure_2400_ac_vermogen_pv_totaal` | `sensor.zephyr_solar_power`; per set `sensor.zephyr_set_1_solar_power` |
| `sensor.zendure_2400_ac_vermogen_offgrid_stopcontact_1` | `sensor.zephyr_set_1_offgrid_power` |
| `sensor.zendure_2400_ac_resterende_ontlaad_tijd` | `sensor.zephyr_battery_empty_at` (tijdstip in plaats van een duur) |
| `sensor.zendure_2400_ac_laatste_kalibratie_dagen` | paneel *Accu* en de diagnose; instelling *Kalibratie na dagen* |
| `sensor.zendure_2400_ac_efficientie_*`, `…_rte_totaal` | paneel *Accu* (rondgangsrendement) |
| — | `sensor.zephyr_set_1_temperature`, `binary_sensor.zephyr_set_1_online`, `binary_sensor.zephyr_set_1_fault` |

## Energie (voor het Energie-dashboard)
| Oud | ZEPHYR |
|---|---|
| tellers van het Gielz-pakket voor laden en leveren | `sensor.zephyr_energy_charged`, `sensor.zephyr_energy_discharged` (kWh, oplopend); per set `sensor.zephyr_set_1_energy_charged`, `…_energy_discharged` |
| PV-teller van de set | `sensor.zephyr_solar_energy`; per set `sensor.zephyr_set_1_solar_energy` |
| — | diagnostisch per set (standaard uit): `…_dc_energy_charged`, `…_dc_energy_discharged` (accukant), `…_grid_input_energy`, `…_output_home_energy`, `…_offgrid_energy` |

Let op: de tellers van ZEPHYR beginnen bij de installatie op 0. Voor de dagen daarvoor rekent *Besparing → Eerdere dagen terugrekenen* met de oude tellers.

## Planner (Forecasting-fork)
| Oud | ZEPHYR |
|---|---|
| `sensor.zendure_forecast_plan` (toestand) | `sensor.zephyr_plan_action` en `sensor.zephyr_plan_reason`; toestand van het plan: `sensor.zephyr_plan_state` |
| `sensor.zendure_forecast_plan` (attributen, plan per kwartier) | attribuut `timeline` van `sensor.zephyr_plan_action`, of de actie `zephyr.get_plan` |
| `input_boolean.dynamisch_laden_loopt` | `sensor.zephyr_plan_action` = `charge` |
| `binary_sensor.forecast_dal_ontladen_geblokkeerd` | `sensor.zephyr_plan_action` = `hold` (vasthouden) |
| `binary_sensor.hvac_ontladen_geblokkeerd`, `sensor.hvac_ontlaad_correctie` | instelling *Correcties → Airco's niet uit de accu* |
| `sensor.ev_ontlaad_correctie` | geen; een verbruiker die niet uit de accu mag, stel je in bij *Correcties* |
| `sensor.zendure_quooker_ontlaad_correctie` | geen instelling nodig: korte pieken komen kort uit het net (stapfilter) en worden apart geteld (diagnose) |
| `input_boolean.forecast_nieuwe_planner_terugleveren` | instelling *Planner → Overschot slim terugleveren* |
| `input_number.forecast_laad_marge`, `input_number.zendure_2400_ac_oplaadmarge` | instelling *Planner → Marge* |
| `input_number.dynamisch_minimale_spread` | vervalt: de planner weegt prijsverschil, verlies en slijtage zelf af (instellingen *Slijtage*, *Drempel netladen*) |
| `input_number.forecast_kalibratie_dagen` | instelling *Kalibratie na dagen* |
| `input_text.dynamisch_nordpool_sensor`, `input_boolean.dynamisch_15_minuten` | instelling *Bronnen → Prijzen* (kwartier- of uurprijzen worden herkend) |
| `input_text.afwijkende_p1_sensor` | instelling *Bronnen → Meter* (één sensor, of afname en teruglevering apart) |
| `input_boolean.zendure_2400_ac_pv_export_uitgeschakeld` | instelling *Planner → Afknijpen* (zonoverschot bij negatieve prijs), gaat automatisch |
| — | `sensor.zephyr_planned_grid_charge`, `sensor.zephyr_planned_export`, `sensor.zephyr_plan_calculated_at`, `binary_sensor.zephyr_expensive_hour` |
| acties van de fork (herberekenen, profiel wissen) | `zephyr.recalculate`, `zephyr.reset_profile` |

## Besparing en kosten
| Oud | ZEPHYR |
|---|---|
| besparingssensoren van het besparingspakket | `sensor.zephyr_savings_today`, `…_savings_month`, `…_savings_year` |
| — | `sensor.zephyr_costs_today`, `…_costs_month`, `…_costs_year` |
| — | kostenlogboek per kwartier: paneel *Diagnose* → *Kostenlogboek exporteren*, of de actie `zephyr.export_costs` |

## Diagnose
| Oud | ZEPHYR |
|---|---|
| `sensor.zendure_diagnose_*`, script diagnose-export | de diagnose-download van HA (*Apparaten en diensten → ZEPHYR → ⋮ → Diagnose downloaden*), zonder serienummers en IP-adressen |

Gielz-entiteiten die hier niet staan (prijsstatistieken, goedkoopste periode, schakelaars van andere modi) hebben geen vervanger: ZEPHYR heeft ze niet nodig.
