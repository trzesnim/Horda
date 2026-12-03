# Scenariusz 3: Kroniki Rubieży — Horda i Ekspedycje (v7.2.0 — 4P / 3P / 2P Co-op RPG/RTS)

**Pliki scenariusza:** `Kroniki_Rubiezy_Horda_Coop.aoe2scenario` (`4P`), `Kroniki_Rubiezy_Horda_Coop_3P.aoe2scenario` (`3P`), `Kroniki_Rubiezy_Horda_Coop_2P.aoe2scenario` (`2P`)  
**Typ rozgrywki:** Obrona przed 14 falami Hordy + Tryb Endless + **Wywiad Głównego Uderzenia (`-83s`) & Kurier Chana (`+47s`)** + **Alerty Przeciążenia Bram & Ostatnia Reduta Cytadeli** + Zegar Fali + Sanktuarium Balansu + 3-poziomowy Posterunek Kwatermistrza P2 (z **Autopilotem `107s`**) + Pasywne Garnizony Sojusznicze (`3P`/`2P`) + 3 Zdarzenia Eksploracyjne (Map PoI) + 4 Questy (w tym dwuetapowe Q2 i Q4) + 6 Settlementów i **Finałowy Boss Fight (Wielki Chan Subotai z Tarczą Gwardii Słoni)**  
**Horyzont czasowy partii:** 60–95 minut  
**Rozmiar mapy:** 200×200 (Olbrzymia)  

---

## 1. Warunki uruchomienia w lobby i konfiguracja wariantów (`4P / 3P / 2P`)

W menu gry wybierz: **Multiplayer -> Host Game -> Game Mode: Custom Scenario (Niestandardowy scenariusz)** i wskaż plik odpowiadający liczbie żywych graczy:

| Wariant / Plik | Gracze Ludzcy | Wolne Sloty (Pasywne AI `NoneAi`) | Właściciel Cytadeli / Muru Q1 | Skala Hordy | Maks. Limit Pop | Chłopi Startowi | Mnożnik Eko | Tarcza Q2 / Regen Chana / Próg SOS |
| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **`4P`** `Kroniki_Rubiezy_Horda_Coop` | `P1, P2, P3, P4` | Brak | `P2` / `P4` | **`100%`** (`1.00`) | `250` (`+30 Q1, +20 Q3`) | `6` (`+0`) | **`100%`** | `400 HP/2s` / `+180 HP/3s` / `>= 35` |
| **`3P`** `Kroniki_Rubiezy_Horda_Coop_3P` | `P1, P2, P3` | **`P4`** (`Byzantines`, Straż Cytadeli `<=12` + Market `(46,148)`) | `P4` / `P2` | **`78%`** (`0.78`) | `275` (`+25` start, `+30 Q1, +20 Q3`) | `7` (`+1`) | **`125%`** | `300 HP/2s` / `+135 HP/3s` / `>= 28` |
| **`2P`** `Kroniki_Rubiezy_Horda_Coop_2P` | `P1, P2` | **`P3`** (`Britons`, Zamek `(48,110)` + 2 Wieże, limit `14`) + **`P4`** (`Byzantines`, limit `10` + Market) | `P4` / `P2` | **`58%`** (`0.58`) | `325` (`+75` start, `+30 Q1, +20 Q3`) | `8` (`+2`) | **`150%`** | `220 HP/2s` / `+100 HP/3s` / `>= 22` |

* **Zasady ogólne wariantów `3P` i `2P`:**
  * W `3P` i `2P` Gracz **`P2` (Czerwony)** przenosi swoje Town Center na wschodnią flankę **`(76, 166)`** i przejmuje obronę Bramy Wschodniej `(104, 162)`, Bramy Handlowej `(104, 193)` oraz Muru Handlowego `Q1` (zachowując Króla-Kwatermistrza w komnacie `(4, 164)`).
  * Wolne sloty (`P4` w `3P`, `P3` i `P4` w `2P`) działają na pasywnym `NoneAi` (nie zbierają surowców, nie stawiają TC ani budynków i nie blokują złóż). Od `12:13` / `14:13` regularnie uzupełniają obrońców wewnątrz Twierdzy (`Pikeman + Crossbowman`, od `35:05`/`35:07` awans na `Halberdier + Arbalester`) i mają włączoną smycz `06f_Ally_Contain_Inside_Fortress` zatrzymującą je przed wyjściem za mury.
  * Wszystkie nagrody surowcowe (Settlementy, Questy, `PoI 1–3`, Kwatermistrz Eko `T1–T3`, pasywny dochód `Q3`) są mnożone przez `eco_reward_mult` (zaokrąglone do wielokrotności `5`), a Szakale `P7` celują wyłącznie w Town Centery aktywnych graczy ludzkich.
  * W `2P` dwie Kolubryny nagrody `Q2` na `(27, 36)` i `(29, 36)` trafiają do **Gracza `P1`** (zamiast pasywnego `P3`).

### Przypisanie slotów, drużyn i cywilizacji (`4P` — w `3P`/`2P` `P2` przejmuje Wschód, a `P4`/`P3` to Pasywne Garnizony)

W scenariuszu numery slotów i przypisane kolory ściśle determinują pozycję bazy, sektor obrony oraz mechaniki triggerów. **Gracze P5–P8 są już fabrycznie ustawieni w pliku scenariusza jako Komputer (AI) z narzuconymi i zablokowanymi cywilizacjami (`lock_civ = True`)**:

| Slot / Kolor | Typ gracza | Rola w scenariuszu i sektor obrony | Drużyna | Przypisana / Rekomendowana cywilizacja |
| :--- | :--- | :--- | :--- | :--- |
| **1 (Niebieski)** | **Człowiek** | **Mistrz Balansu i Obrońca Bramy Centralnej:** Kontroluje nieśmiertelnego Inżyniera Balansu (Króla w odizolowanej komnacie na `(4, 138)`), broni podejścia pod Bramę Centralną `(104, 114)` przed atakiem Magów P7 i Tytanów P8; odpowiada za stałą wizję celów (stałe Revealers). Startuje z **2 domkami**. | **Drużyna 1** | **Bizancjum** (tanie kontry i wytrzymałe budynki pod napór w centrum), **Brytowie** (daleki zasięg łuków na Magów i Snajperów), **Teutoni**, **Czesi** |
| **2 (Czerwony)** | **Człowiek** | **Cytadela Sojuszu, Kwatermistrz i Koordynator Handlu:** Chroni centralną Cytadelę Sojuszu (Feitoria na `54, 146` z +3000 HP — jej upadek to natychmiastowa porażka!). Obsługuje odizolowany **Posterunek Kwatermistrza Twierdzy `(4, 164)`** (odblokowywany w `10:00`, aktywowany wyłącznie Królem P2 co 4 minuty z 3-stopniowym skalowaniem w `10:00`, `20:00` i `30:00`), zarządza Placem Targowym `(3..23, 177..198)` oraz Marketem Q1 `(195, 194)`. Startuje z **6 domkami** (+20 pop room od 0:00) i `+20` Bonus Pop Cap w 0:01. | **Drużyna 1** | **Hiszpanie** (**Kluczowy wybór!** Bonus drużynowy **+25% złota z handlu** na 190-kratkowym szlaku), **Portugalczycy**, **Frankowie**, **Burgundczycy** |
| **3 (Zielony)** | **Człowiek** | **Strażnik Przełęczy Północnej:** Broni Bramy Północnej `(48, 100)` przed szturmami Berserkerów P5 i Snajperów P6; zabezpiecza wyłom saperski w północnym lesie w Fali 9 (`54:00`, alarm 2 min wcześniej o `52:00`); ma najbliżej do Q2 (Klif Artylerii). Startuje z **2 domkami**. | **Drużyna 1** | **Celtowie** (szybka piechota i machiny do kontrowania snajperów), **Goci** (masowa produkcja piechoty), **Polacy**, **Rzymianie** |
| **4 (Żółty)** | **Człowiek** | **Obrońca Skrzydła Wschodniego i Szlaku Handlowego:** Broni Bramy Wschodniej `(104, 162)` i Bramy Handlowej `(104, 193)`; odpiera natarcia ze Wschodu (G1/G3), chroni szlak handlowy przed rajdami od `47:00` oraz wschodni wyłom w lesie w Fali 12 (`76:00`, alarm 2 min wcześniej o `74:00`); ma najbliżej do Q1. Startuje z **2 domkami**. | **Drużyna 1** | **Litwini** (Leitis przebijający pancerz Słoni-Tanków P8!), **Hindustańczycy** (wielbłądy na kawalerię i słonie), **Węgrzy**, **Saraceni** |
| **5 (Turkusowy)** | **Komputer (AI — narzucony w scenariuszu)** | **Awangarda Hordy (Szturmowcy, Berserkerzy i Saperzy):** Kontroluje Obozy G1 Północny `(76, 72)` i Wschodni `(132, 152)` oraz Q1 Karawanseraj `(154, 190)`. Wysyła Berserkerów, Huskarlów, Petardy, Płonące Wielbłądy, Tarany i Halabardników. | **Drużyna 2** | **Wikingowie (Vikings)** *(Zablokowana w scenariuszu — `lock_civ = True`)* |
| **6 (Fioletowy)** | **Komputer (AI — narzucony w scenariuszu)** | **Korpus Oblężniczy (Snajperzy Imperialni i Artyleria):** Kontroluje Obóz G2 Akademia Snajperów `(68, 34)` oraz Q2 Klif Artylerii `(28, 32)`. Wysyła Snajperów Imperialnych (zasięg 19), Moździerze Oblężnicze (Glass Cannon 70 HP, zasięg 21, nie niszczące drzew, spowolnione pociski 3.2) oraz Onagery wyrębujące lasy. | **Drużyna 2** | **Turcy (Turks)** *(Zablokowana w scenariuszu — `lock_civ = True`)* |
| **7 (Szary)** | **Komputer (AI — narzucony w scenariuszu)** | **Zakon Magów i Zagon Dywersyjny (Wsparcie i Eco-Raids):** Kontroluje Obóz G2 Klasztor Magów `(148, 72)` oraz Q4 Krwawy Ołtarz `(105, 20)`. Spawnuje Arcymaga Tarczy (Imam dający kolumnie P7 +8/+8 pancerza i lokalne leczenie +25 HP/3s) oraz Szakale Eco-Raiders (7 ataku) polujące na wieśniaków pod TC. | **Drużyna 2** | **Saraceni (Saracens)** *(Zablokowana w scenariuszu — `lock_civ = True`)* |
| **8 (Pomarańczowy)**| **Komputer (AI — narzucony w scenariuszu)** | **Żelazny Legion, Cytadele Tytanów i Finałowy Boss:** Kontroluje Cytadelę Północną `(142, 24)`, Cytadelę Wschodnią `(176, 56)` oraz Q3 Skarbiec Krasnoludów `(142, 118)` (Krepost). Wysyła Żelazne Słonie (1450 HP, odporne na mnichów) oraz **Wielkiego Chana Subotaia (4500 HP)** w Ostatnim Szturmie na 3 bramy po upadku wszystkich 6 Twierdz. Od 18:00 **wszyscy gracze AI (`P5–P8`)** otrzymują technologię `Faith`. | **Drużyna 2** | **Persowie (Persians)** *(Zablokowana w scenariuszu — `lock_civ = True`)* |

### Wymagane parametry pokoju (Lobby Settings)

* **Tryb gry (Game Mode):** **Niestandardowy scenariusz (Custom Scenario)** -> plik `Kroniki_Rubiezy_Horda_Coop`.
* **Poziom trudności AI w lobby (AI Difficulty):** **Ekstremalny (Extreme)** — **KRYTYCZNE!** AI w Age of Empires II na niższych poziomach trudności zachowuje się nieporadnie taktycznie. Ustawienie **Extreme** gwarantuje, że jednostki Hordy po otrzymaniu rozkazów ze skryptów sprawnie wybierają cele, nie blokują się i nie robią głupot podczas szturmu. Natomiast wielkością fal i statystykami Hordy steruje niezależnie **Sanktuarium Balansu na żywo w trakcie gry** `(4, 138)`.
* **Widoczność mapy (Map Visibility):** **Normalna (Normal)** — Mgła Wojny jest aktywna. Nad środkiem każdego budynku Questu i Settlementu wisi stały odsłaniacz punktowy (`Map Revealer`, `LOS = 4`), dzięki czemu kluczowe cele strategiczne są stale widoczne i klikalne pod Mgłą Wojny, a pozostała część rubieży wymaga aktywnego zwiadu.
* **Limit populacji (Population Limit):** **200** — scenariusz dynamicznie zwiększa limity: Gracz 2 otrzymuje na start 6 domków (kompensacja 20 popu zajmowanego przez Feitorię w 0:00) oraz w 0:01 `+20` Bonus Pop Cap, zburzenie Q1 (Karawanseraj) daje stałe `+30` popu (limit 230), a zburzenie Q3 (Skarbiec Krasnoludów) daje kolejne `+20` popu (limit 250 dla całej drużyny!).
* **Zasoby i Wiek startowy (Starting Resources & Age):** **Domyślne / Standardowe (zdefiniowane w scenariuszu)** — gracze ludzcy P1–P4 startują z 500F, 600W, 400G, 300S, 6 chłopami, skautem oraz wybudowanymi domkami (~5 kratek na północ od krawędzi TC: 2 domki dla P1/P3/P4 i 6 domków dla P2). Graczom AI (P5–P8) scenariusz zeruje zasoby w 0:00 i automatycznie bada kolejne ery i technologie kowalskie w triggerach.
* **Zablokuj drużyny (Lock Teams):** **Wyłączone (Unchecked)** — krytyczne, aby trigger inicjalizujący (`01_Init_Diplomacy_And_Cartography`) mógł poprawnie skonfigurować i utrzymać sojusze P1–P4 oraz wrogość wobec P5–P8.
* **Prędkość gry (Game Speed):** **Normalna (1.7x)** (lub preferowana przez drużynę).
* **Zablokuj prędkość gry (Lock Speed):** **Włączone (Checked)** — zapobiega przypadkowej zmianie tempa w trakcie partii wieloosobowej.
* **Wszystkie technologie (All Techs):** **Wyłączone (Unchecked)** — unikalne drzewka technologiczne cywilizacji mają kluczowe znaczenie.
* **Dozwolone kody (Allow Cheats):** **Wyłączone (Unchecked)**.
* **Wskazówka strategiczna dotycząca cywilizacji:** Jeśli Gracz 2 (lub dowolny inny gracz) wybierze **Hiszpanów**, ich bonus drużynowy (**+25% złota z handlu**) w połączeniu ze 190-kratkowym szlakiem handlowym i Placem Targowym w lewym dolnym rogu generuje ogromne zasoby złota, niezbędne do utrzymania imperialnych armii w late-game.

---

## 2. Sanktuarium Balansu — Zmiana trudności na żywo w trakcie meczu `(4, 138)`

Na samej zachodniej krawędzi mapy `(4, 138)` znajduje się szczelnie odizolowana skalnymi klifami (`x=1..7, y=133..143`) i gęstym pasem lasu o grubości 6 kratek (`x=8..13`) komnata `5×9` (`x=2..6, y=134..142`), stale widoczna dla `P1–P4` (`MAP_REVEALER`), w której stoi nieśmiertelny **Inżynier Balansu (Król Gracza 1)**:

* **Ruch Królem w GÓRĘ `(4, 135)` (Flaga Północna + Pochodnie):** Zwiększa poziom trudności o **+1 stopień**.
* **Ruch Królem w DÓŁ `(4, 141)` (Flaga Południowa + Pochodnie):** Zmniejsza poziom trudności o **-1 stopień**.
* **Automatyczny powrót, dynamiczny panel Objectives i logowanie:** Po wejściu na flagę Król jest natychmiast zatrzymywany rozkazem `stop_object` i teleportowany na środek komnaty `(4, 138)`. Aktualny poziom trudności wyświetla się na żywo w nagłówku panelu Celów (`order = 109`), a na czacie wszystkich 4 graczy pojawia się wpis `[LOG BALANSU]`.
* **Brak blokad czasowych:** Zmiana poziomu trudności jest dostępna w każdym momencie gry (brak sztucznych timerów blokujących). Odwrócony porządek topologiczny triggerów w silniku AoE2 zabezpiecza przed wielokrotnym przeskokiem poziomu w jednym ticku. Wszystkie warianty fal, wyłomy saperskie (`F9` i `F12`), rajdy Szakali oraz szturmy na szlak handlowy są w 100% skalowane do wybranego poziomu trudności.
* **Gwarancja obecności jednostek specjalnych (`mandatory_min_one`):** Kluczowe jednostki oblężnicze i specjalne (Żelazne Słonie, Arcymagowie, Moździerze, Snajperzy, Berserkerzy, Kamikaze, Tarany) mają w rejestrze flagę `mandatory_min_one = True` — na poziomach `-1` i `-2` nigdy nie są redukowane poniżej `1` sztuki w grupie (redukcja liczebności odbywa się kosztem zwykłych jednostek w tej samej grupie; jeśli grupa składa się wyłącznie z pojedynczej jednostki obowiązkowej, zachowuje ona `1` szt.).
* **5 poziomów trudności (z odwracalnymi liczbami całkowitymi delty HP, bez kumulacyjnego dryfu):**
  * **Poziom `-2` (Bardzo Łatwy):** **-40% liczebności kolejnych fal** oraz **-30% HP** wroga (dwukrotność delty 15%).
  * **Poziom `-1` (Łatwy):** **-20% liczebności kolejnych fal** oraz **-15% HP** wroga (pojedyncza delta 15%).
  * **Poziom `0` (Domyślny):** **100% bazowej liczebności fal** i bazowe statystyki.
  * **Poziom `+1` (Trudny):** **+25% liczebności kolejnych fal** oraz **+15 HP i +2 Ataku** wroga.
  * **Poziom `+2` (Ekstremalny):** **+50% liczebności kolejnych fal** oraz **+30 HP i +4 Ataku** wroga.

---

## 3. Opis rozgrywki i układ Twierdzy Sojuszu

Wszyscy 4 gracze startują na równych warunkach (500 żywności, 600 drewna, 400 złota, 300 kamienia, 6 wieśniaków, 1 skaut oraz wybudowane domki na północ od TC) wewnątrz Twierdzy Sojuszu w południowo-zachodniej części mapy:

* **Domki startowe (~5 kafelków od północnej krawędzi TC):** Gracze P1, P3 i P4 rozpoczynają grę z **2 wybudowanymi domkami** (po północnej stronie TC, z dala od skupisk zasobów), dzięki czemu nikt nie jest „housed” w pierwszych sekundach gry. Gracz P2 rozpoczyna z **6 domkami**, które w 0:00 kompensują 20 populacji zajmowane przez pre-postawioną Feitorię.
* **Zegar Fali i Skrót Zasad (`TL;DR`) w zakładce Objectives:** Na samej górze panelu Celów (`order = 110`) wyświetla się na żywo licznik **`Zegar Fali: Fala X/14 za MM:SS`**, aktualizowany bezpiecznie co 30 sekund (zbudowany na statycznych banerach UI bez użycia podatnego na crashe silnika efektu `display_timer`). Dodatkowo po kliknięciu ikony **Objectives** na górnym pasku okna gry (jak i w zakładce **Hints**), na samej górze listy (`order = 210..207`) wyświetla się 4-częściowe **`TL;DR`** z najważniejszymi zasadami i rolami graczy (ukryte ze stałego HUD-u podczas rozgrywki dzięki `display_on_screen = 0`).
* **Plac Handlowy Graczy w lewym rogu mapy `(3..23, 177..198)`:** W lewym dolnym narożniku bazy znajduje się duży, czysty plac o wymiarach 22×22 kratek — idealne miejsce na wybudowanie Targowisk wszystkich 4 graczy.
* **10-kratkowy korytarz handlowy na całej długości mapy (`y = 189..199`):** Od lewego rogu (`x = 2`) aż do prawego rogu mapy (`x = 199`) ciągnie się 10-kratkowy pas wolny od drzew i skał z brukowanym traktem na `y = 194`.
* **Wspólna wizja i stały podgląd celów (`LOS = 4`):** Wszyscy gracze mają od startu zbadaną **Kartografię**. Nad środkiem każdego budynku Questu i Settlementu (oraz nad komnatami `(4, 138)` i `(4, 164)`) wisi stały odsłaniacz, dzięki czemu kluczowe cele są zawsze widoczne i klikalne pod Mgłą Wojny.
* **Cytadela Sojuszu (Feitoria — `P2` w `4P`, `P4` w `3P`/`2P`) i Ostatnia Reduta:** W centrum Twierdzy `(54, 146)` stoi **Feitoria** o jawnym pułapie **`6000 HP`** (`Operation.SET`, `+20` limitu populacji). Jej utrata oznacza porażkę drużyny. Gdy HP Cytadeli spadnie poniżej **`40%` (`< 2400 HP`, przy zachowaniu `> 0 HP`)**, uruchamia się jednorazowa **Ostatnia Reduta Cytadeli**: alarm dźwiękowy z flarą `(54, 146)`, natychmiastowa naprawa **`+1000 HP`** oraz mobilizacja Gwardii Cytadeli (**`6x Halabardnik + 6x Arbalester`** dla właściciela Cytadeli na osobnych polach wokół `(54, 152)`).
* **Alerty Przeciążenia Bramy (`SOS`):** Niezależne czujniki na Bramie Północnej, Centralnej i Wschodniej sprawdzają co `30 s` (ze starterami fazowymi `5s / 7s / 9s` — zawsze poza falami na `:00/:30`!) łączną liczbę wrogów `P5–P8` w strefie bramy. Przekroczenie progu (**`4P: >= 35`, `3P: >= 28`, `2P: >= 22`**) odpala flarę, dźwięk i alert `[SOS - BRAMA ...]` (cooldown `60 s`).
* **Trzy przełęcze bojowe + Brama Handlowa:** Brama Północna `(48, 100)`, Centralna `(104, 114)`, Wschodnia `(104, 162)` oraz Południowa Brama Handlowa `(104, 193)` są zamknięte pełną **Wzmocnioną Palisadą (+600 HP)** z **Bramą Palisadową (+600 HP)** i **2 Wieżami Strażniczymi**.
* **Działanie Mnichów:** Mnisi graczy (`P1–P4`) działają normalnie (leczą i konwertują zwykłe jednostki wroga). Mnisi komputerowi (`P5–P8`) mają zablokowaną konwersję, natomiast Arcymagowie (`P7`) leczą pobliskie jednostki Hordy obszarowo (`+25 HP` co `3s` w strefie Bramy Centralnej).
* **Posterunek Kwatermistrza Twierdzy Gracza 2 `(4, 164)` (odblokowywany w `10:00` po Fali 1, skalujący się w czasie):** Na zachodniej krawędzi mapy znajduje się druga szczelnie odizolowana klifami komnata `5×9` (`x=2..6, y=160..168`, oddzielona od Sanktuarium P1 i od bazy gęstym pasem lasu `x=8..13`), w której stoi nieśmiertelny **Kwatermistrz (`Król P2` na `4, 164`)** oraz **dwie wizualnie różne Flagi Rozkazów** (`FLAG_A` na północy i `FLAG_B` na południu). Aby wydać rozkaz, Gracz 2 musi podejść **wyłącznie swoim Królem (`UnitInfo.KING.ID`)** na wybraną flagę (po aktywacji Król jest automatycznie zatrzymywany i cofany na środek komnaty `(4, 164)`):
  * **Poziom 1 — Mały Bonus (`10:00 – 20:00`):** Flaga Północna `(4, 161)` = **`4x Konkwistador + 1x Mangonel`** wokół `(54, 149)`; Flaga Południowa `(4, 167)` = **`+125 Żywności, +125 Drewna, +100 Złota`** dla każdego `P1–P4` *(bez naprawy murów)*.
  * **Poziom 2 — Średni Bonus (`20:00 – 30:00`):** Flaga Północna `(4, 161)` = **`4x Konkwistador + 2x Kolubryna (Bombard Cannon)`** wokół `(54, 149)`; Flaga Południowa `(4, 167)` = **`+200 Żywności, +200 Drewna, +200 Złota`** dla każdego `P1–P4` oraz naprawa Twierdzy i Muru Handlowego `Q1` o **`+250 HP`**.
  * **Poziom 3 — Duży Bonus (`od 30:00+`):** Flaga Północna `(4, 161)` = **`6x Elitarny Konkwistador + 2x Kolubryna + 2x Taran Oblężniczy (Siege Ram)`** na 10 polach wokół `(54, 149)`; Flaga Południowa `(4, 167)` = **`+300 Żywności, +300 Drewna, +300 Złota`** dla każdego `P1–P4` oraz naprawa Twierdzy i Muru Handlowego `Q1` o **`+500 HP`**.
  * **Bramka `10:00`, wspólny czas odnowienia (`240 s` / 4 minuty) i Autopilot (`107 s`):** Posterunek odblokowuje się po Fali 1 w **`10:00`** (`timer=600`). W każdym progu obie flagi dzielą jeden wspólny resetowalny cooldown (`looping=True` z autodezaktywacją): wybór jednej opcji dezaktywuje obie flagi na 4 minuty, a po odnowieniu cała drużyna otrzymuje wyróżniony komunikat `[KWATERMISTRZ P2 - GOTOWY!]` z flarą na `(4, 164)` oraz sygnałem dźwiękowym dla Gracza 2. Jeśli Gracz 2 nie wyda rozkazu w ciągu **`107 s`** od gotowości, **Autopilot** automatycznie wysyła **awaryjne `60%` pakietu Eko** (zaokrąglone do `5`, bez naprawy murów) i uruchamia standardowy cooldown `240 s` (ręczny wybór zawsze daje 100% lub wojsko!). Awans o `20:00` / `30:00` automatycznie przełącza na wyższy poziom i resetuje gotowość.
* **Trzy Zdarzenia Eksploracyjne na Mapie (Map PoI — jednorazowe dla pierwszego odkrywcy z `P1–P4`, promień detektora `r=3`):**
  * **PoI 1 — Opuszczony Obóz Inżynierów `(30, 76)` (odblokowywany w `10:00`):** `Outpost` (`30, 75`) + pochodnie (`28/32, 76`) na otwartym terenie przed lasem NW. Pierwszy gracz, który wyśle tam oddział (`30±3, 76±3`) po `10:00`, zdobywa **`2x Taran` `(29/31, 76)` + `2x Petarda` `(29/31, 77)`** oraz **`+200 Drewna i +200 Złota` dla wszystkich sojuszników (`P1–P4`)**.
  * **PoI 2 — Zaginiona Karawana `(124, 178)`:** `Gold Mine` + pochodnie (`122/126, 178`) na SE (poza detektorem `Q1` i `G1_East`). Pierwszy odkrywca (`124±3, 178±3`) zapewnia drużynie **`+350 Żywności i +350 Złota` dla każdego gracza** oraz trwały podgląd na **Obóz Karawany `Q1 (154, 190)`**.
  * **PoI 3 — Kamień Wędrowca i Zwiadowcy `(50, 90)`:** `Outpost` (`50, 89`) + pochodnie (`48/52, 90`) na polanie na północ od bazy (poza detektorem `G1_North`). Pierwszy odkrywca (`50±3, 90±3`) werbuje **`2x Lekka Kawaleria (Light Cavalry)`** na `(49, 90)` i `(51, 90)`, daje drużynie **`+150 Kamienia i +150 Złota` dla każdego gracza (`P1–P4`)** oraz stale odsłania podejście do **brodu rzecznego `(122, 62)`**.

---

## 4. Harmonogram fal, eskalacja czasowa i taktyki specjalne

* **Harmonogram fal głównych (Fale 1–14):**
  * **Fala 1 (8:30):** Szturm Feudalny **bez taranów i bez jednostek specjalnych**.
  * **Fala 2 (13:00):** Szturm Feudalny **z pierwszym Taranem i Mangonelem oraz zwiadem na Bramę Centralną, bez jednostek specjalnych**.
  * **Fala 3–6 (`18:00`, `23:30`, `29:00`, `34:30` — co 5,5 min / `330 s`):** Stopniowy napływ elity i klas specjalnych (w Fali 3 na Bramę Centralną uderzają już Rycerze i Taran z obozu `G2_Mages`, w Fali 4 dołącza pierwszy Arcymag Tarczy; od 18:00 cała Horda `P5–P8` otrzymuje technologię `Faith` utrudniającą masowe konwersje).
  * **Fale 7–14 (rozrzedzone odstępy co 6–8 min — czas na kontratak na mapę):**
    * **Fala 7 (`40:30` — *Signature: Pancerna Szarża*):** `18x Cavalier` (`G2_Mages`) oraz `16x Cavalier + 2x Siege Ram` (`G3_North`).
    * **Fala 8 (`47:00`):** Imperial Age + 1. uderzenie na Szlak Handlowy.
    * **Fala 9 (`54:00`):** Imperial Age + **Wyłom Północny** (alarm 2 min wcześniej o `52:00`).
    * **Fala 10 (`61:00` — *Signature: Noc Szakali + Atak na Trade Line*):** zmasowany zagon aż **`22` Szakali Dywersyjnych** przeciwko ekonomii połączony z rajdem na Szlak Handlowy.
    * **Fala 11 (`68:30` — *Signature: Nawałnica Artylerii i Snajperów*):** `8x Snajper Imperialny` i `4x Moździerz Oblężniczy` z `G2_Snipers` oraz `4x Moździerz Oblężniczy` z `G3_East` (pełne `8` szt.).
    * **Fala 12 (`76:00`):** Late Imperial + **Wyłom Wschodni** (alarm 2 min wcześniej o `74:00`; 3. Rajd Handlowy przeniesiony do Fali 13 dla wyrównania presji).
    * **Fala 13 (`84:00` — *Signature: Straż Przednia Tytanów + Atak na Trade Line*):** `3x Arcymag Tarczy` (`G2_Mages`), po **`6x Żelazny Słoń-Tank`** z `G3_North` i `G3_East` oraz **3. uderzenie na Szlak Handlowy**.
    * **Fala 14 (`92:00`):** Finałowy szturm kampanii z udziałem wszystkich aktywnych obozów i rajdem handlowym, uzbrajający bramki Trybu Endless.
  * **Główne Uderzenie (Losowy Front Fali, zapowiedź `-83 s` przed F5–F14):** Dokładnie **`83 s` przed każdą falą od F5 do F14** (`w_sec - 83`, zero kolizji z `:00/:30` i `11+17k`) 1-tickowa kaskada `Chance` (`33% / 50% / fallback`) losuje jedną z 3 bram (Północną, Centralną lub Wschodnią), puszcza flarę, ostrzega na czacie i wyświetla baner w `Objectives` (`order=108`). W momencie fali na wylosowaną bramę uderza dodatkowy koszyk posiłków piechoty, łuczników i jazdy (skalowany przez `horde_scale` oraz `scale_comp_for_level`, **bez Słoni, Moździerzy i Imamów**): *F5–F6* (`10x Pikeman + 8x Crossbowman + 6x Knight`), *F7–F10* (`14x Halberdier + 12x Arbalester + 8x Cavalier`), *F11–F14* (`18x Halberdier + 14x Arbalester + 12x Paladin`).
  * **Kurier Chana (`+47 s` po falach F5, F7, F9, F11 i F13 — synergia anulowania Głównego Uderzenia):** `47 s` po fali wyrusza opancerzony wóz **`RELIC_CART (1304)`** (`P8`, `250 HP`, pancerz `2/4`, prędkość `1.05`, status bohatera) jedną z 3 czystych tras (Centralną przez bród `(122, 62)`, Wschodnim objazdem `(118, 146) -> (166, 142)` lub Północną przez bród `(84, 30)`), sygnalizowany flarami na starcie oraz po `60s` i `120s`. Zniszczenie go przed dotarciem do celu (lub w limicie `220 s`) przyznaje każdemu graczowi **`+200 Złota i +200 Żywności` (× `eco_reward_mult`)** i **ANULUJE najbliższe Główne Uderzenie**!
  * **Ochrona polan spawnu przed zamurowaniem:** W momencie wybuchu każdej fali (i odwetu) w zewnętrznych punktach spawnu Hordy ewentualne budynki/mury graczy postawione na samej polanie spawnu (`±6`, bez naruszania baszt `y=183..184` i muru `y=186` z Q1) są natychmiast niszczone (`kill_object`).
  * **Tryb Endless (od `102:00`, co `600 s` / 10 minut):** Cykliczne uderzenia generowane indywidualnie przez ocalałe Settlementy na bieżącym poziomie trudności (w tym dwuflankowe rajdy Szakali z Bramy Północnej i Wschodniej prosto w strefy ekonomiczne P3 i P4).
* **Rozłączna 3-stopniowa eskalacja czasowa z twardym limitem i arytmetyczną separacją timerów (zero kolizji klatek):**
  * **Pętla popychania bram (`02e`, start `0:11`, interwał `17 s`):** uruchamiana po `11 s`, dzięki czemu wykonuje się w sekundach $11 + 17k$ (`28, 45, 62...`), całkowicie omijając wielokrotności `30 s` aż do 192. minuty gry. Badania technologii AI (`01d–01f`) są przesunięte o `+23 s` poza spawny Fal 1, 3 i 6 (`8:53`, `18:23`, `34:53`).
  * **Bieg 1 (`20:17 – 35:18`):** Pierwsza mobilizacja Hordy: **+5 HP i +1 Ataku** co 5 min (3 ticki: `25:17, 30:17, 35:17` -> łącznie `+15 HP, +3 Ataku`).
  * **Bieg 2 (`35:18 – 55:18` — wyłącza Bieg 1 w `2118 s`):** Furia Late-Game: **+8 HP i +1 Ataku** co 5 min (4 ticki: `40:18, 45:18, 50:18, 55:18` -> łącznie `+32 HP, +4 Ataku`).
  * **Bieg 3 (`55:18 – 65:30` — wyłącza Bieg 2 w `3318 s`):** Eskalacja Endgame: **+10 HP i +1 Ataku** co 5 min (2 ticki: `60:18, 65:18` -> łącznie `+20 HP, +2 Ataku`).
  * **Twardy Wyłącznik Końcowy (`65:30` / `3930 s`):** Na stałe wyłącza wszystkie pętle eskalacji — Horda zatrzymuje się na maksymalnym pułapie **`+67 HP i +9 Ataku`** i statystyki nie rosną już w dalszej grze (w tym w Trybie Endless).
* **Taktyki specjalne Hordy po 47. minucie:**
  * **Wybrane fale od `47:00` (Fale 8, 10, 13, 14 i Endless) — Atak na Trade Line (zależny od `G3_East`):** Wydzielony korpus z Taranami Oblężniczymi, Paladynami i Konnymi Łucznikami spawnuje się na `(162, 180)` i uderza z rozkazem `attack_move` na `(96, 194)` (w lewo w stronę Bramy Handlowej `(104, 193)`, atakując mur Q1 lub korytarz handlowy i bazę graczy).
  * **Wyrąb lasu przez Saperów Oblężniczych (zależny od `G2_Snipers`, podwójny alarm: 2 minuty oraz 30 sekund przed wycinką, liczebność jednostek skalowana trudnością `-2..+2`):**
    * **Fala 9 (`54:00` — wczesny alarm z flarą o `52:00`, drugi alarm i pre-spawn o `53:30`):** Wrogie Onagery wycinają korytarz `6×11` kratek w **Północnym Lesie `(75, 95 .. 80, 105)`**, którym wchodzą Snajperzy Imperialni, Halabardnicy i Onagery P6.
    * **Fala 12 (`76:00` — wczesny alarm z flarą o `74:00`, drugi alarm i pre-spawn o `75:30`):** Wrogie Onagery wycinają korytarz `11×6` kratek we **Wschodnim Lesie `(99, 137 .. 109, 142)`**, którym wchodzą Kusznicy, Halabardnicy i Onagery P6.

---

## 5. Bestiariusz Hordy — 6 wyspecjalizowanych klas + Finałowy Boss (z Poświatą Bohatera)

| Jednostka specjalna (Od której minuty) | Rola i specjalizacja | Sposób pokonania / Kontra |
| :--- | :--- | :--- |
| **1. Taran-Żółw / Żelazny Słoń** *(od 34:30 — Słoń Bojowy P8)* | **Tank i Niszczyciel Budynków:** **1450 HP** (z korektą -20 HP po Bloodlines), prędkość **`0.72`**, **+10/+12 pancerza**, **odporny na konwersję**. Ma **+140 obrażeń przeciwko budynkom i murom**, ale zadaje **zawsze tylko 3 obrażenia jednostkom** (pełna odporność na buffy ataku z Kuźni, eskalacji i trudności)! | W walce z armią jest niegroźny — zignorujcie go, wybijcie resztę fali, a potem otoczcie Halabardnikami (+60 bonus dmg) zanim dojdzie do zamków. |
| **2. Szakale Dywersyjne** *(od 18:00 — Huzarzy P7)* | **Eco-Raiders:** Prędkość **`1.62`**, **+6 pancerza na strzały**, **zawsze 7 ataku** (skalują wyłącznie HP). Wjeżdżają z rozkazem `MOVE` przez Bramę Północną lub Wschodnią prosto pod TC atakować chłopów (są wykluczone z globalnego `attack_move` na bramach bocznych)! | Schowajcie chłopów do TC i cofnijcie kilku rycerzy/pikinierów. |
| **3. Arcymag Tarczy** *(od 23:30 — Imam P7)* | **Lokalny Support Bramy Centralnej:** Gdy stoi w strefie `37×37` (promień 18 kratek wokół `110, 114`) przed Bramą Centralną `(104, 114)`, daje **wyłącznie swojej kolumnie `P7` `+8/+8` Pancerza** oraz **LOKALNIE leczy (`+25 HP/3s`)** wszystkie jednostki Hordy przebywające w tej strefie! | Ma złotą poświatę, flarę co 20s, **240 HP** (**120 HP** po Q4), **3/4 pancerza** i **regenerację 5 HP/s**. Automat dwustanowy: zabicie Imama przed bramą natychmiast zdejmuje tarczę z `P7` i wyłącza leczenie. |
| **4. Moździerz Oblężniczy** *(od 29:00 — Onager P6)* | **Artyleria Dalekosiężna (*Glass Cannon*):** **70 HP** (**nie skaluje HP** z eskalacją/trudnością!), pancerz **`0/3`**, prędkość **`0.58`**, **21 zasięgu**, **+75 ataku**, promień wybuchu **2,6 kratki**, **spowolniony lot pocisków (`3.2`)** ułatwiający uniki. Pociski mają **`Blast Attack Level = 2`** (nie ścinają drzew wokół bram). | **Martwa strefa 6 kratek (`Minimum Range = 6`)**, **70 HP** i strzał raz na **10 s**. Łatwy do zniszczenia po dopadnięciu jazdą lub strzelcami. |
| **5. Snajperzy Imperialni** *(od 18:00 — Janczarzy P6)* | **Egzekutor pojedynczych celów:** **90 HP**, **19 zasięgu**, **+85 ataku** (~107 dmg w jeden cel). | Strzelają co **6,5 s** — zasypcie ich grupą tanich jednostek lub dojedźcie kawalerią. |
| **6. Berserkerzy i Kamikaze** *(od 18:00 — P5)* | **Szturmowcy i Saperzy:** Szybcy (`1.40–1.50`), wysoki atak wręcz / wybuch obszarowy `2,4`. | **0 pancerza przeciw strzałom** — wycinajcie ich łucznikami i kusznikami zanim dobiegną. |
| **7. Kurier Chana** *(47s po F5, F7, F9, F11, F13 — Relic Cart `1304` P8)* | **Mobilny Cel Wywiadu:** **250 HP**, pancerz **`2/4`**, prędkość **`1.05`**, status Bohatera (odporny na konwersję), nieuzbrojony (nie zatrzymuje się do walki). Jedzie 1 z 3 czystych tras z flarami na starcie, w `60s` i `120s` (timeout `220s`). | Przechwycenie go w 3 minuty kawalerią lub łucznikami daje drużynie `+200G/+200F` (`× eco_reward_mult`) i **ANULUJE następne Główne Uderzenie**! |
| **8. Wielki Chan Subotai** *(Finałowy Boss P8 — po upadku 6 Settlementów)* | **Dowódca Ostatniego Szturmu:** **4500 HP**, **`45` ataku dystansowego**, **8/10 pancerza**, prędkość **`0.85`** (maszeruje w szyku z Żelaznymi Słoniami), status Bohatera (odporny na konwersję i skalowanie HP/Atk). Po upadku 6 Settlementów aura Imama zostaje wyłączona, a morale Hordy załamuje się (`P8` traci połowę Furii Settlementów: **`-42 HP, -4 Ataku`**). Dopóki w strefie bitwy `(15..140, 85..185)` żyje przynajmniej 1 **Żelazny Słoń (`P8`)**, Chan regeneruje **`+180 HP` co 3 sekundy** (*Tarcza Gwardii Słoni*). Po **60-sekundowym ostrzeżeniu** uderza na **3 bramy**: z `(116, 114) -> (54, 146)` z eskortą `6x Żelazny Słoń + 16x Paladyn + 4x Taran Oblężniczy`, `2x Arcymag P7` z `(118, 122)` oraz po `10x Paladyn + 10x Heavy Cav Archer + 2x Taran Oblężniczy` na Bramę Północną `(68, 60) -> (48, 136)` i Wschodnią `(116, 162) -> (68, 152)`. | W ciągu 60s wycofajcie armię i zabezpieczcie wszystkie 3 bramy; przed Bramą Centralną zlikwidujcie gwardię Żelaznych Słoni (co wyłączy regenerację Chana!) i skoncentrujcie ogień na Subotaiu. |

---

## 6. Cztery Questy poboczne (Q1–Q4) i Adaptacja Hordy

Każdy ukończony Quest powoduje spektakularne zawalenie się pobocznych wież i budynków obozu (`kill_object` w promieniu `±14`), zapewnia potężne, stałe wzmocnienie dla wszystkich 4 graczy, ale wywołuje również **Adaptację Hordy** (niewielki wzrost HP i ataku wrogich jednostek w rejestrze):

1. **`Q1 - Karawanseraj (Mur Handlowy, +30 Pop, +20% Eko)` `(154, 190)`:**
   * Po zburzeniu usuwa wrogie wieże strażnicze P5, stawia **Kamienny Mur Obronny na `y = 186` z dwoma 2-kratkowymi otworami wypadowymi (`x = 122..123` oraz `x = 170..171`) osłoniętymi Basztami `KEEP` na `y = 184`** oraz **pojedyncze sojusznicze Targowisko w prawym rogu mapy `(195, 194)`**.
   * W połączeniu z Waszym placem na Targowiska w lewym rogu bazy `(3..23, 177..198)` daje to maksymalny szlak handlowy przez całą szerokość mapy (190 kratek!).
   * Daje **+30 Limit Populacji na stałe** (`230 pop`), **+20% szybszą pracę Wieśniaków**, **+25% szybsze Wozy Handlowe**, 4 darmowe Wozy i +500 Złota dla każdego gracza.
   * *Adaptacja Hordy:* **+8 HP i +1 Ataku**.
2. **`Q2: Klif Artylerii (28,30) - zniszcz 2 Baszty Bombardowe, by zdjac tarcze Uniwersytetu`** `(28, 32)` (Dwuetapowy):**
   * *Etap 1/2 (Baterie Artyleryjskie):* Po obudzeniu garnizonu `Q2` na czacie pojawia się alert z flarą `(28, 30)` i włącza się osłona regenerująca Uniwersytetu P6 (`+400 HP` co 2s), dopóki na przedpolu stoją obie wysunięte **Baszty Artyleryjskie (`Bombard Tower`)** na `(24, 34)` i `(32, 34)`. Zniszczenie obu baszt zdejmuje tarczę (alternatywnie Uniwersytet można przebić skoncentrowanym ogniem).
   * *Etap 2/2 (Nagroda):* Darmowa Balistyka, Chemia, Inżynierowie Oblężniczy i Thumb Ring, **+2 Zasięgu i +4 Ataku** strzelców, **+12% prędkości i +4 Ataku** jazdy, **+12% prędkości** konnych strzelców, **`2x Kolubryna (Bombard Cannon)` dla Gracza 3 na `(27, 36)` i `(29, 36)`** oraz trwały podgląd nad Settlementem **`G2 - Akademia Snajperów` `(68, 34)`**.
   * *Adaptacja Hordy:* **+8 HP i +1 Ataku**.
3. **`Q3 - Skarbiec Krasnoludów (+20 Pop i Duzy Staly Dochod)` `(142, 118)`:**
   * **+20 Limit Populacji na stałe** (`250 pop`) oraz jednorazowo +600 Złota i +300 Kamienia dla każdego gracza.
   * Stały dochód surowcowy co minutę **dla każdego z 4 graczy (`P1–P4`)**: **+100 Żywności, +100 Drewna, +90 Złota i +20 Kamienia co 60s** (`310/min` na gracza = `1240/min` dla drużyny).
   * *Adaptacja Hordy:* **+10 HP i +1 Ataku**.
4. **`Q4 - Krwawy Ołtarz (+30% HP Armii, +40% Produkcji i Klasztor P1)` `(105, 20)` (Dwuetapowy):**
   * *Etap 1/2 (Zburzenie Ołtarza i Kontratak):* Po zburzeniu Klasztoru P7 zabudowa obozu się zawala, w gruzach pojawia się neutralny **Relikt `(105, 20)`**, a z `(105, 34)` nadciąga Krwawy Odwet Zakonu (`6x Heavy Camel Rider + 6x Elite Mameluke + 4x Elite Steppe Lancer`). Należy przetrwać **30 sekund** rytuału.
   * *Etap 2/2 (Ukończenie Rytuału):* **+30% Max HP i +2/+2 Pancerza** dla piechoty, jazdy i strzelców, **+40% szybsza produkcja** w budynkach wojskowych (w tym `Krepost` i `Donjon`), obniżenie HP Arcymagów do **120 HP**, oczyszczenie zarezerwowanego placu `(56..60, 150..154)` (oznaczonego dwiema pochodniami narożnymi `(56, 150)` i `(60, 154)`) oraz budowa **Klasztoru Gracza 1 na `(58, 152)` wraz z `2x Mnich` na `(57, 155)` i `(59, 155)`** wewnątrz Twierdzy.
   * *Adaptacja Hordy:* **+10 HP i +1 Ataku**.

---

## 7. Sześć Settlementów Hordy i Gradacja Furii (Stopnie 1–3)

Zburzenie każdego Settlementu powoduje natychmiastowe zawalenie się pobocznych zamków, wież i budynków koszarowych obozu (`kill_object` w promieniu `±14`), trwale wycofuje jego oddziały z kolejnych fal 1–14 oraz z Trybu Endless, deaktywuje jego garnizony i smycze terytorialne (detektor `±20` dla `G1–G3` i `Q2–Q4`, `±14` dla `Q1`, wyłącznie dla jednostek wojskowych `ObjectType.MILITARY`, `quantity=1`; smycz reagująca co `2s`), nagradza drużynę surowcami oraz wywołuje natychmiastowy kontratak (z bramy odpowiadającej kierunkowi obozu: Północnej, Centralnej lub Wschodniej) i wzmocnienie pozostałych obozów zależne od stopnia obozu (**Grade 1–3**):

* **Grade 1 (Obozy zewnętrzne — nagroda `+700 Żywności i +700 Złota`, Furia `+8 HP i +1 Ataku`):**
  * **`G1 - Północny` `(76, 72)`:** usuwa Berserkerów i Petardy. Kontratak (Brama Północna): `8x Cavalier + 10x Pikeman`. Furia: **+8 HP i +1 Ataku** dla pozostałych wrogów.
  * **`G1 - Wschodni` `(132, 152)`:** usuwa Huskarlów i Płonące Wielbłądy. Kontratak (Brama Wschodnia): `8x Cavalier + 10x Pikeman`. Furia: **+8 HP i +1 Ataku**.
* **Grade 2 (Obozy wyspecjalizowane — nagroda `+1000 Żywności i +1000 Złota`, Furia `+14 HP i +1 Ataku`):**
  * **`G2 - Akademia Snajperów` `(68, 34)`:** usuwa Snajperów, Moździerze Oblężnicze oraz wyłomy Saperów w Fali 9, 12 i Endless. Kontratak (Brama Północna): `10x Cavalier + 12x Halberdier`. Furia: **+14 HP i +1 Ataku**.
  * **`G2 - Klasztor Magów` `(148, 72)`:** usuwa Arcymagów i Szakale. Kontratak (Brama Centralna): `10x Cavalier + 12x Halberdier`. Furia: **+14 HP i +1 Ataku**.
* **Grade 3 (Główne Cytadele Hordy — nagroda `+1500 Żywności i +1500 Złota`, Furia `+20 HP i +2 Ataku`):**
  * **`G3 - Cytadela Północna` `(142, 24)`:** usuwa Taran-Żółwie / Żelazne Słonie z natarcia północnego. Kontratak (Brama Centralna): **`1x Żelazny Słoń + 12x Paladin + 14x Halberdier`**. Furia: **+20 HP i +2 Ataku**.
  * **`G3 - Cytadela Wschodnia` `(176, 56)`:** usuwa Taran-Żółwie / Żelazne Słonie z natarcia wschodniego oraz rajdy na Szlak Handlowy w Falach 8, 10, 13, 14 i Endless. Kontratak (Brama Wschodnia): **`1x Żelazny Słoń + 12x Paladin + 14x Halberdier`**. Furia: **+20 HP i +2 Ataku**.

* **Rekomendowana kolejność celów wypraw (optymalna ścieżka drużyny):**
  1. **`Q1 Karawanseraj` (`~20–30 min`):** otwiera handel przez całą mapę, buduje Mur Handlowy oraz daje `+20%` szybkości pracy chłopów i `+30` populacji.
  2. **`Q3 Skarbiec Krasnoludów`:** zapewnia drużynie potężny, stały dochód pasywny **`+310` surowców/min na gracza** (`+1240/min` drużynowo) oraz `+20` populacji.
  3. **`G2 Akademia Snajperów` oraz `G2 Klasztor Magów`:** zburzenie `G2 Akademia` **przed `54:00`** całkowicie zapobiega obu Wyłomom Saperskim w lesie i wyłącza Moździerze; zburzenie `G2 Klasztor` wyłącza Imamów oraz rajdy Szakali.
  4. **Zostawienie najbliższego obozu `G1 Północny` lub `G1 Wschodni` na koniec:** po zburzeniu 6. obozu armia ma bardzo blisko pod Bramę Centralną na finałową walkę z Wielkim Chanem Subotaiem.

**Warunek Zwycięstwa (Czterofazowy Finał `07a -> 07b -> 07c -> 07d`):**
1. **Faza 1 (`07a` — Ostrzeżenie 60s, zdjęcie aury/połowy Furii i zatrzymanie Zegara Fal):** Rozbicie wszystkich 6 Twierdz Hordy zdejmuje ewentualną aktywną tarczę `+8/+8` z `P7` i dezaktywuje triggery aury Imama (`02a–02d`), obniża statystyki `P8` o połowę skumulowanej Furii Settlementów (`-42 HP, -4 Ataku`), zatrzymuje eskalację czasową, fale Trybu Endless oraz wszystkie triggery Zegara Fal (`00_Wave_Timer_UI_*` / `Tick_*`), przełącza nagłówek Celów na **`Zegar Fali: OSTATNI SZTURM WIELKIEGO CHANA!`**, czyści polanę `(110..124, 108..128)` z ewentualnych budynków graczy, odsłania `(104, 114)` / `(116, 114)` i daje graczom **60 sekund** na wycofanie armii.
2. **Faza 2 (`07b` — Spawn Bossa na 3 bramach i Tarcza Gwardii Słoni):** Po 60 sekundach **Wielki Chan Subotai** (`4500 HP`, prędkość `0.85`) rusza z `(116, 114)` na `(54, 146)` z eskortą `6x Żelazny Słoń + 16x Paladyn + 4x Taran Oblężniczy` i `2x Arcymag P7` z `(118, 122)`, wsparty dodatkowo przez dwa skrzydła oskrzydlające na Bramie Północnej `(68, 60) -> (48, 136)` oraz Wschodniej `(116, 162) -> (68, 152)` (po `10x Paladyn + 10x Heavy Cav Archer + 2x Taran Oblężniczy`). Dopóki w strefie bitwy **`(15..140, 85..185)`** żyje przynajmniej 1 Żelazny Słoń `P8`, pętla `07b_Boss_Elephant_Guard_Heal` regeneruje Chana o `+180 HP` co `3s` (wybicie Słoni ze strefy wyłącza leczenie z komunikatem na czacie).
3. **Faza 3 (`07c` — Potwierdzenie Spawnu):** Trigger pośredni weryfikuje fizyczną obecność żywego Chana na mapie i dopiero wtedy aktywuje cel finałowy.
4. **Faza 4 (`07d` — Zgładzenie Chana):** Pokonanie **Wielkiego Chana Subotaia** zapewnia Drużynie 1 natychmiastowe **Zwycięstwo**! (Utrata Cytadeli Sojuszu P2 na `(54, 146)` oznacza natychmiastową porażkę). 
