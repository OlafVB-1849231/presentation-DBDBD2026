

Voorstellen om te cutten:

- Naive evaluation: Misschien wel een belangrijke stap in de uitleg, maar vorgaande presentatie gebruikt ook al semi-naive. Dus misschien valt het wel te volgen zonder?
- Bij resultaten wat minder in depth gaan in de verklaring waarom het in sommige gevallen beter werkt, bij AAJ misschien volledig skippen aangezien het "optimale geval" niet echt voorkomt. Maar we eerder kleine improvements zien accross the board.
- In plaats van per implementation de slowdown te gaan verklaren, enkel bij de laatste zeggen dat de slowdown bij deze en de vorigen niet significant zijn \
- Eventueel slide 12 en 13 combineren
- Slide 9 verwijderen -> hash partition op slide 10 wel laten zien en doorkruisen
- Op slide 19 de rechter plot verwijderen -> kost tijd om deze uit te leggen en in plaats daarvan gewoon mondeling vertellen


stap 2 en 3 gebaseerd op een plan waar links wordt gebouwd
stap 4 op een plan waar rechts wordt gebouwd

eventeel de box van slide 12 verwijderen door de tested configurations ernaaast te zetten en dit erbij te vertellen dat 2,3 en 4 niet compatibel zijn

op slide 15: "Speedup relative to Base; combined enables Edge, AAJ and partTC together" verwijderen

Speedup relative to base: different graphs benefit from differnt optimizations.


slide 16:
alle punten op de lijn hebben geen winst/verlies door toevoegen optimalisatie


dataset niet vermelden in slide 16

maar in situaties waar dit voorkomt is de join ook groot dus effectieve performance improvement blijft relatief klein

relatief en absolute waarden in intervallen tonen op slide 17 (alsook op 16 en 18)

relative gains: a - b
absolute gains: x ms - y ms


rechter chart van slide 19 naar backup slide


op slide 20: grijs blokje in 1 zin zeggen

However it should be noted that there are many possible optimized plans, can we choose the best plan at runtime, can we switch between iterations?




after -> on top of op poster

nmmertjes op plan ipv. pijlen op poster
2 kolommen: rechts experimenten links motivatie/optimalisaties