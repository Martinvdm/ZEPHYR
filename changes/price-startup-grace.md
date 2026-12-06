### Geen reparatie over onleesbare prijzen bij het opstarten

Bij een herstart heeft de prijssensor van HA's eigen Nord Pool al een waarde voordat ZEPHYR de prijzen per kwartier kan opvragen. Daardoor verscheen kort de reparatie "Prijzen van … niet leesbaar". ZEPHYR maakt die reparatie nu pas aan als de prijzen 10 minuten achter elkaar onleesbaar blijven. Worden ze in de tussentijd leesbaar, dan komt er geen melding.
