### Tekort van een set blijft bewaard over een herstart
- De tekortperiodes per set (de set levert of laadt minder dan zijn eigen limiet, bijv. door warmte) gingen bij een herstart van HA verloren, net als `shortfall_24h`. Ze worden nu elke 5 minuten en bij het stoppen bewaard, en na de start teruggezet.
- Een periode die nog liep bij het stoppen, komt terug als afgesloten op het moment van stoppen.
- Bij herladen (een instelling opslaan) gaat de lopende periode gewoon door.
