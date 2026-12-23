# Előfizetés-figyelő – Home Assistant integráció

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz)
[![Validate](https://github.com/christophv32/ha-elofizetesek/actions/workflows/validate.yml/badge.svg)](https://github.com/christophv32/ha-elofizetesek/actions/workflows/validate.yml)

Mennyit fizetsz havonta **Netflixre, zenére, tárhelyre, appokra**, mikor újulnak meg, és **melyik drágult**. A számláid és a szolgáltatók leveleiből olvassa ki, amit pedig nem talál meg, azt egy gombbal kézzel is felveheted. A kártya vele együtt települ.

<img src="images/kartya.png" alt="A kártya: havi összeg, megoszlás és az előfizetések listája" width="420">

*(A képeken minden előfizetés és összeg kitalált.)*

## Mit tud?

- **Havi és éves összeg** forintban. Az éves díjat elosztja, az eurót és a dollárt átváltja.
- **Megújulás**: melyiket mikor vonják le legközelebb, és értesítés előtte pár nappal, amikor még le tudod mondani.
- **Áremelés**: jelzi az előre bejelentettet (mikortól, mennyi), és azt is, ha csendben lett drágább.
- **Lejáró és lemondott** előfizetések jelölése. Ezeket az összegbe már nem számolja bele.
- **Elfelejtett számlák**: ha egy rendszeres számla egyszer nem jön meg, szürkére vált.
- **Kézi felvitel** a kártya **+** gombjával, postafiók nélkül is.

## Mit ismer fel?

| Honnan jön a levél | Mit |
| --- | --- |
| **Apple** (App Store, Apple Music, iCloud) | megújulás, áremelés, lejárat |
| **Google Play** | megújulás, díj |
| **Stripe** (sok kisebb szolgáltató, például AI-eszközök számlája) | díj áfával, időszak |
| **ChatGPT** | előfizetés, díj |
| **Telekom** | havi számla |
| **AlzaPlus+, Amazon Prime, Tractive, Zwift** | megújulás vagy lejárat |
| **Paddle** | lemondás |
| **Bármi más** magyarul vagy angolul | ⚠️ ha a levélben szerepel, hogy megújul, mennyi és milyen gyakran. Ezt minden szolgáltatónál külön nem tudtam ellenőrizni |

A felsoroltakat valódi leveleken próbáltam ki. A **Netflix**, a **Spotify**, a **YouTube**, a **Disney+**, a **Max**, a **Microsoft** és a **Yettel/One** leveleire még nem volt mintám. Ezeket addig vedd fel kézzel, vagy [küldd el egy hibajegyben](https://github.com/christophv32/ha-elofizetesek/issues) a levél feladóját, tárgyát és szövegét, **a neved, a címed és a számlaszám nélkül**.

## Összekötés lépésről lépésre

Ha csak kézzel vinnéd fel az előfizetéseidet, az 1. lépést kihagyhatod.

### 1. Postafiók összekötése (IMAP)

> Már használod a [Magyar csomagfigyelőt](https://github.com/christophv32/ha-csomagfigyelo) vagy más, IMAP-ra épülő integrációt? Akkor a postafiókod már össze van kötve. Csak a szűrőt kell kibővítened (lásd lent), és ugorj a 2. lépésre.

1. **Alkalmazásjelszó:** a Google-fiókodban kapcsold be a [kétlépcsős azonosítást](https://myaccount.google.com/security), majd az [alkalmazásjelszavak oldalán](https://myaccount.google.com/apppasswords) kérj egyet `Home Assistant` néven.
2. **Címke (ajánlott):** így a Home Assistant csak ezeket a leveleket látja. A Gmail keresőjében nyomd meg a szűrő ikont, másold be ezt a **Tartalmazza a szavakat** mezőbe:

   ```text
   from:(email.apple.com OR googleplay-noreply@google.com OR stripe.com OR openai.com OR telekom.hu OR paddle.com OR prime@amazon.de OR tractive.com OR zwift.com OR netflix.com OR spotify.com OR disneyplus.com OR hbomax.com OR youtube.com) OR subject:(előfizetés OR előfizetésed OR tagságod OR subscription OR membership)
   ```

   **Szűrő létrehozása** → **Címke alkalmazása** → `Elofizetes`. Ha már van `Csomag` címkéd a csomagfigyelőhöz, **ugyanazt** is megadhatod, akkor nem kell új IMAP-bejegyzés.
3. **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → IMAP**

| Mező | Mit írj be |
| --- | --- |
| Felhasználónév | a teljes e-mail-címed |
| Jelszó | a 16 betűs alkalmazásjelszó, szóközök nélkül |
| Szerver | `imap.gmail.com` |
| Port, Karakterkészlet | maradjon `993` és `utf-8` |
| Mappa | `Elofizetes` (címke nélkül: `INBOX`) |
| IMAP keresés | `UNDELETED` (`INBOX` esetén maradjon `UnSeen UnDeleted`) |

**Outlook, Hotmail, Live:** a Microsoft megszüntette a jelszavas belépést, ezért ezeket az IMAP integráció nem éri el. Állíts be az Outlookban szabályt, amely a leveleket egy figyelt (például Gmail) fiókba **átirányítja** vagy **továbbítja**. A továbbított (`FW:`, `Fwd:`, `Továbbítva:`) levelet is felismeri.

**Több postafiók:** add hozzá mindegyiket külön, és a 2. lépésben jelöld be mindet.

### 2. Telepítés

1. HACS → jobb felső ⋮ → **Egyéni tárolók** (Custom repositories) → `https://github.com/christophv32/ha-elofizetesek`, típus: **Integration**.
2. Keresd meg a **Előfizetés-figyelő** integrációt, telepítsd, és indítsd újra a Home Assistantet.
3. **Beállítások → Eszközök és szolgáltatások → Integráció hozzáadása → Előfizetés-figyelő**

<img src="images/beallitas.png" alt="Az integráció beállításai" width="420">

- **Figyelt postafiókok**: amelyekre a számláid jönnek. Üresen is hagyhatod.
- **Az IMAP beállítása helyettem**: hagyd bekapcsolva, ettől jönnek át a hosszú levelek teljesen.
- **Átváltás forintra**: naponta letölti az Európai Központi Bank árfolyamait.
- **Szóljon ennyi nappal előtte**: reggel 9-kor küld eseményt, ebből lesz az értesítés.

HACS nélkül: másold a `custom_components` mappában lévő mappát a `config/custom_components/` alá, majd indítsd újra.

A már meglévő leveleid közül csak a legutolsót dolgozza fel. A meglévő előfizetéseidet érdemes az elején kézzel felvenni. Ha később levél jön ugyanarról, nem kettőzi meg, hanem az áremelést és a lemondást is jelzi mellette.

## Kártya

Irányítópult → szerkesztés → **Kártya hozzáadása → Előfizetés-figyelő**.

> **Nem látod a kártyát?** Előbb az integrációt kell hozzáadni a **Beállítások → Eszközök és szolgáltatások** alatt, a HACS csak letölti. Utána frissítsd az oldalt, telefonon zárd be és nyisd meg az alkalmazást. A kártya magától bekerül a **Beállítások → Irányítópultok → ⋮ → Erőforrások** közé. Ha az erőforrásaidat YAML-ban vezeted, neked kell felvenned: `/elofizetesek/elofizetesek-card.js`, típusa `module`.

<img src="images/szerkeszto.png" alt="A kártya szerkesztője" width="640">

```yaml
type: custom:elofizetesek-card
title: Előfizetéseim
design: szines         # szines | tema (a felületed színei)
sort: datum            # datum | ar | nev
bar: true              # megoszlás csík
yearly: false          # az éves összeg legyen a nagy
hide_empty: false
max: 12
```

### Kézi felvitel

A kártya jobb felső sarkában a **+** gomb. Egy régebbi fizetés napját is megadhatod, abból kiszámolja a következőt.

<img src="images/urlap.png" alt="Új előfizetés űrlapja a kártyán" width="420">

Módosítani a **Beállítások → Eszközök és szolgáltatások → Előfizetés-figyelő** oldalon tudod, a fogaskerékkel. Az X (két koppintás) leveszi a listáról. **Magát az előfizetést ez nem mondja le**, azt a szolgáltatónál kell.

## Értesítések

Minden fontos dologról `elofizetesek_esemeny` esemény jön. A `tortent` mező értéke: `megujul`, `dragul`, `uj`, `lejar` vagy `lemondva`.

```yaml
alias: Előfizetés értesítés
triggers:
  - trigger: event
    event_type: elofizetesek_esemeny
conditions:
  - "{{ trigger.event.data.tortent in ['megujul', 'dragul'] }}"
actions:
  - action: notify.mobile_app_telefonod
    data:
      title: >-
        {% set e = trigger.event.data %}
        {{ '📈 Drágul' if e.tortent == 'dragul' else '🔁 Hamarosan megújul' }}: {{ e.nev }}
      message: >-
        {% set e = trigger.event.data %}
        {% if e.tortent == 'dragul' %}
        {{ e.regi_osszeg | default(e.osszeg) }} → {{ e.uj_osszeg | default(e.osszeg) }} {{ e.penznem }}
        {% else %}
        {{ e.nap }} nap múlva, {{ e.uj_osszeg if e.uj_ettol is defined and e.uj_ettol <= e.megujul else e.osszeg }} {{ e.penznem }}
        {% endif %}
mode: queued
```

## Entitások és műveletek

| Entitás | Tartalom |
| --- | --- |
| `sensor.elofizetesek_havi_koltseg` | havi összeg, az `elofizetesek` attribútumban a lista |
| `sensor.elofizetesek_eves_koltseg` | éves összeg |
| `sensor.elofizetesek_kovetkezo_megujulas` | a következő levonás napja |
| `sensor.elofizetesek_aktiv_elofizetesek` | hány aktív előfizetésed van |
| `calendar.elofizetesek_megujulasok` | a megújulások naptárként |

Műveletek: `elofizetesek.hozzaadas`, `elofizetesek.torles` (`id`).

## Adatvédelem

- A levelek feldolgozása **teljes egészében a saját Home Assistantedben** történik. Bankszámlához vagy kártyához nem kapcsolódik.
- A levelek szövegét nem tárolja. Az előfizetés nevét, díját és megújulását jegyzi meg helyben. A nevedet, címedet, kártyádat, számlaszámodat nem.
- Egyetlen külső lekérés van: az Európai Központi Bank napi árfolyamfájlja. Ezzel semmit nem küld el rólad, és ki is kapcsolhatod.
- Az előfizetések listája nem kerül be az előzmények adatbázisába, csak a havi és éves összeg.

## Tudnivalók

- Az átváltás a jegybanki középárfolyam, a bankod ennél valamivel drágábban számol.
- A legtöbb szolgáltató nem minden levonásról ír. Ilyenkor a megújulást az utolsó ismert dátumból számolja tovább, amíg lemondásról nem jön levél, vagy le nem veszed.
- A változó összegű számláknál (Telekom) a magasabb összeget nem jelzi áremelésnek.
- A cégnevek a tulajdonosaik védjegyei. A projekt egyik szolgáltatóhoz sem kötődik.

## Hibakeresés

```yaml
logger:
  logs:
    custom_components.elofizetesek: debug
```

Nem látszik a kártya? Lásd a [Kártya](#kártya) résznél.

## Licenc

[MIT](LICENSE)

Árfolyamok: Európai Központi Bank.
