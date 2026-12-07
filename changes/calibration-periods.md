### Kalibratie van de set vastleggen

Als een set zelf kalibreert (socStatus 1), legt ZEPHYR die periode vast. Per periode bewaart het:

- begin, einde en duur;
- de SoC aan het begin en aan het eind;
- de grenzen van de set;
- wat de set bij het begin deed (laden, leveren of standby);
- de energie die tijdens de periode is geladen en geleverd;
- per pack de SoC, de toestand, het vermogen en de celspanningen, aan het begin en aan het eind.

Ook staat erbij hoe de periode eindigde: de set was klaar, ZEPHYR stopte na 2 uur met wachten, de set ging offline, of de periode eindigde terwijl HA uit stond. Per set blijven de laatste 20 periodes bewaard, ook na een herstart van HA. Een kalibratie die nog loopt, gaat na de herstart door met de oude begintijd. De periodes staan in de diagnose (`calibration_periods`) en in het logboek (`set_calibration_start` / `set_calibration_end`). Het paneel krijgt per set `calibration_stats`: aantal, mediaan en langste duur.
