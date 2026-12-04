### Diagnose: uitvoering per dag weer zichtbaar; plan bijgesteld; eigenverbruik uit beide
OPDRACHT-herstart-standby-eigenverbruik-runs (§3.5, plan tegen werkelijkheid).
- **Uitvoering per dag:** de backend geeft de acties met de letters van de planner (L, H, H0, N, X); het paneel zocht op namen en toonde daardoor alleen de datums. Nu staan Laden, Vasthouden, Leveren enz. er weer, met wat niet is uitgevoerd en waarom.
- **Plan bijgesteld:** per dag "Plan bijgesteld: n kwartieren anders dan het dagplan (Vasthouden → Leveren 5, …)" (`plan_changed`).
- **Eigenverbruik `both`:** "geschat uit 3 periodes (13 W) en 3 dagen (12 W)", met beide lijsten. Dagen die niet tellen staan grijs met de reden (eerste dag, uitschieter).
