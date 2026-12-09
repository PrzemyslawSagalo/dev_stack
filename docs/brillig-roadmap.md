# Brillig — Stage 0 (Architektura, Logika i Bramka Akceptacji)

**Cel:** Zamienić wymagania biznesowe w jednoznaczny, walidowalny kontrakt architektury i reguł **zanim powstanie jakikolwiek kod**.

## Przepływ Stage 0

```mermaid
flowchart LR
    NL["Blok 1: Discovery & Event Storming<br/>(biznes · DDD · Hotspots)"]
    C4["Blok 2: Model granic<br/>model.c4 (LikeC4 + @likec4/mcp)"]
    SPEC["Blok 3: Logika i kontrakty<br/>spec.md (DMN + typy + inwarianty)"]
    VAL["Blok 4: Walidacja modelu<br/>likec4 validate & export json"]
    GATE["Blok 5: Human Approval Gate<br/>Jawna akceptacja człowieka"]

    NL --> C4
    NL --> SPEC
    C4 --> VAL
    SPEC --> GATE
    VAL -->|Valid| GATE
    VAL -->|Error| C4
```

## Co dokładnie dzieje się w Stage 0

| Krok | Artefakt | Narzędzie / Forma | Co definiuje | Efekt / Bramka |
| :--- | :--- | :--- | :--- | :--- |
| **1. Discovery biznesowe** | Wsad biznesowy (cel + zdarzenia + Hotspoty) | Event Storming (**Excalidraw / Miro**) + lekki zapis (**OpenSpec** / Markdown) | Wartość biznesową, **Bounded Contexts**, zdarzenia domenowe i sporne *Hotspoty* | Zero domysłów AI — ludzie rozstrzygają biznes i ryzyko przed projektem |
| **2. Granice modułów** | `model.c4` | LikeC4 + `@likec4/mcp` | Granice DDD, rozdział **Functional Core / Imperative Shell** oraz dozwolone krawędzie zależności $G_{\text{arch}}$ | Maszynowy graf dozwolonych importów (`likec4 export json`) |
| **3. Reguły decyzyjne** | Tabele DMN w `spec.md` | Tabele decyzyjne (DMN-style) | Kompletne mapowanie kombinacji warunków na wynik — bez ukrytych gałęzi `else` | Jednoznaczna specyfikacja logiki biznesowej |
| **4. Zamknięte stany** | Typy algebraiczne w `spec.md` | `typing.Literal` + `typing.assert_never` | Zamknięty zbiór dopuszczalnych stanów i wyników (np. `PASS` / `FAIL` / `UNKNOWN`) | Podstawa do wyczerpującego sprawdzania przypadków |
| **5. Inwarianty** | Lista reguł w `spec.md` (opcjonalnie `.qnt`) | Inwarianty (+ opcjonalny **Quint** dla złożonych protokołów stanowych) | Własności, których system nigdy nie może złamać (np. błąd / timeout ≠ `PASS`) | Kontrakt, który nie zależy od szczegółów implementacji |
| **6. Walidacja i akceptacja** | Zatwierdzony pakiet Stage 0 | `likec4 validate --no-layout` + decyzja człowieka | Sprawdza poprawność składni/semantyki `.c4` i wymaga jawnego „OK” od człowieka | **Blokuje pisanie kodu** dopóki kontrakt nie jest spójny i zaakceptowany |

---

## Blok 1: Discovery & Event Storming (Agile + DDD)

```mermaid
flowchart LR
    VAL["1. Cel biznesowy<br/>Wartość · ROI · ryzyko<br/>(co budujemy i dlaczego)"]
    ES["2. Event Storming (ludzie)<br/>Events · Commands · Policies ·<br/>Bounded Contexts"]
    HOT["3. Zamknięcie Hotspotów<br/>Niejasności · stany brzegowe ·<br/>scenariusze awarii"]
    OUT["Wyjście Bloku 1<br/>Bounded Contexts → model.c4<br/>Policies + Inwarianty → spec.md"]

    VAL --> ES --> HOT --> OUT
```

| Element warsztatu (ludzie + biznes) | Co zespół rozstrzyga (AI tylko wyłapuje luki) | Mapowanie 1:1 w Stage 0 |
| :--- | :--- | :--- |
| **Business Value / ROI** | Jak funkcja zarabia, oszczędza albo ogranicza ryzyko? Co tniemy jako *non-goal*? | Zakres zmiany + kryterium wartości |
| **Bounded Contexts** | Gdzie przebiegają granice odpowiedzialności i języka domeny (*Ubiquitous Language*)? | Moduły oraz dozwolone/zakazane krawędzie w **`model.c4`** |
| **Domain Events + Commands** | Co wywołuje zmianę i jakie zdarzenia biznesowe powstają w cyklu życia? | Zamknięte **typy algebraiczne** (`Literal` + `assert_never`) |
| **Policies (Reguły biznesowe)** | Jakie kombinacje zdarzeń i warunków wyzwalają konkretną decyzję lub akcję? | **Tabele decyzyjne DMN** w `spec.md` |
| **Inwarianty domenowe** | Czego system **nigdy** nie może złamać (spójność stanu, idempotencja, determinizm, *fail-closed*)? | **Inwarianty** w `spec.md` (brak danych / timeout → `UNKNOWN`) |
| **Hotspots (czerwone karteczki)** | Konflikty biznesowe, przypadki brzegowe, awarie zewnętrznych źródeł i niejednoznaczności | **Bramka przed kodem** — AI nie zgaduje, dopóki człowiek nie zamknie każdego *Hotspotu* |

| Narzędzie w Bloku 1 | Rola | Granica odpowiedzialności |
| :--- | :--- | :--- |
| **Excalidraw / Miro** | Warsztat Event Stormingu na żywo | **Ludzie myślą o biznesie** i zamykają *Hotspoty* |
| **OpenSpec** (lub lekki Markdown delta) | Zapis decyzji biznesowych w Git (*Agile / brownfield*) | **AI** pilnuje spójności, wyłapuje brakujące gałęzie i tłumaczy wynik na `model.c4` + `spec.md` |
