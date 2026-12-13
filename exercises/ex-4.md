# Exercise 4

## 1

### 1-1

```
llama_kv_cache: CPU KV buffer size =   576.00 MiB
```

Resources: 

- Memory: 2.1 GB file size + 576 MiB KV-Cache + 512 MiB `cache_ram` + Puffer $\approx$ ca. 3200 → `3584Mi` request, `4Gi` Limit
- CPU: `2` request, `4` limit (threads)

### 1-3

#### 1-3-1

| compose.yml            | kubernetes                |
| ---------------------- | ------------------------- |
| ollama                 | Deployment (llama Server) |
| modell-laden           | PersistentVolumeClaim     |
| campus-mcp             | Deployment (Campus MCP)   |
| campus-mcp environment | ConfigMap                 |
| app                    | Job                       |
| app environment        | ConfigMap + Secret        |

### 1-3-2

> Siehe auch 1-1

Qwen2.5-3B hat 36 Schichten, 2 KV-Köpfe und Kopfdimension 128, in f16 also 2 Byte pro Wert. Pro Token 2 (K und V) × 36 × 2 × 128 × 2 B = 36 KiB. Mal 16384 Token ergibt ≈ **576 MiB**, was dem Log-Wert entspricht.

Unter last wächst der Verbrauch bis auf das Limit an, der höchste gemessene Wert war 3104 MiB im `anon` und 968 MiB im `file` memory.

### 1-3-3

Der Modell-Neustart dauert eine Weile, und in dieser Zeit würden alle Anfragen abgelehnt werden, obwohl Valkey diese vielleicht beantworten könnte. Man bleibt lieber erreichbar und nimmt in Kauf, dass Anfragen, die wirklich ein Modell brauchen nicht durchgehen.

## 2

### 2-1

#### 2-1-1

- Sitzung lesen → Zustand ist im Pod gespeichert, deswegen können requests, die von vorherigem Zustand abhängen nur klappen wenn sie zufällig auf dem gleichen Pod landen.
- Bestätigungen → Der Pod, auf dem sie gelandet sind hatte gar keine Bestätigungen offen.
- Werkzeugergebnisse → Oft None, weil wieder der Pod angesteuert wird, der keine Werkzeuge verwendet hat, einmal 0 weil sein Werkzeug nicht bestätigt wurde.
- Buchung sichtbar → Hat dementsprechend auch nicht funktionieren können.
- raum_buchen zweimal mit denselben Argumenten → failed, weil das tool nicht idempotent ist. 

#### 2-1-2

Ein Teil der Aufrufe scheitert, weil dem jeweiligen Pod die Sitzung nicht bekannt ist. Die Sitzungs-ID steht nur im Memory des jeweiligen Pods, also kann es passieren, dass die Sitzung mit Pod A erstellt wird, dann weitere Fragen aber an Pod B gehen, der die Sitzungs-ID, die der erste Pod vergeben hat nicht kennt, und deshalb mit einem Fehler antwortet, der für den client so aussieht als hätte A die Sitzung beendet.

### 2-3

#### 2-3-1

Vorher:

```
✓ Pods hinter campus-api: {'campus-api-6b6c6cb88d-pb5v8': 15, 'campus-api-6b6c6cb88d-4rkrj': 15}
✓ Frage von Pod campus-api-6b6c6cb88d-4rkrj: Status wartet_auf_bestaetigung {'werkzeug': 'raum_buchen', 'argumente': '{"raum": "O-108", "datum": "2026-11-06", "uhrzeit": "09:45", "name": "Testgruppe 7909"}'}
✗ Sitzung lesen 10-mal: NICHT gefunden auf campus-api-6b6c6cb88d-pb5v8: 5, gefunden auf campus-api-6b6c6cb88d-4rkrj: 5
    Bestätigung [409] von Pod campus-api-6b6c6cb88d-pb5v8: Die Sitzung wartet auf keine Bestätigung (Status fertig).
    Bestätigung [409] von Pod campus-api-6b6c6cb88d-pb5v8: Die Sitzung wartet auf keine Bestätigung (Status fertig).
✗ Zwei gleichzeitige Bestätigungen: Statuscodes [409, 409] (erwartet [200, 409]), aber Pod campus-api-6b6c6cb88d-pb5v8 kannte die Sitzung gar nicht
✗ Werkzeugergebnisse im Checkpoint, 6-mal gelesen: [None, None, 0, None, None, None] (erwartet jedes Mal 1, None = nicht gefunden)
✗ Buchung in raum_frei sichtbar: 0 von 6 Abfragen
✗ raum_buchen zweimal mit denselben Argumenten: Fehler: O-108 ist am 2026-11-06 um 09:45 belegt (gebucht von Testgruppe 7909). Frei sind n
✓ raum_buchen mit anderem Namen: Fehler: O-108 ist am 2026-11-06 um 09:45 belegt (gebucht von Testgruppe 7909). Frei sind n
```

Nachher:

```
✓ Pods hinter campus-api: {'campus-api-58d47d8c58-mnpdj': 16, 'campus-api-58d47d8c58-t4bvs': 14}
✓ Frage von Pod campus-api-58d47d8c58-t4bvs: Status wartet_auf_bestaetigung {'werkzeug': 'raum_buchen', 'argumente': '{"raum": "O-108", "datum": "2026-11-06", "uhrzeit": "08:00", "name": "Testgruppe 5658"}'}
✓ Sitzung lesen 10-mal: gefunden auf campus-api-58d47d8c58-mnpdj: 6, gefunden auf campus-api-58d47d8c58-t4bvs: 4
    Bestätigung [409] von Pod campus-api-58d47d8c58-t4bvs: Die Sitzung wird gerade bearbeitet (Sperre). Später noch einmal versuchen.
    Bestätigung [200] von Pod campus-api-58d47d8c58-mnpdj: Der Raum O-108 wurde am 2026-11-06 um 08:00 Uhr erfolgreich für die Testgruppe 5658 gebucht.
✓ Zwei gleichzeitige Bestätigungen: Statuscodes [200, 409] (erwartet [200, 409])
✓ Werkzeugergebnisse im Checkpoint, 6-mal gelesen: [1, 1, 1, 1, 1, 1] (erwartet jedes Mal 1, None = nicht gefunden)
✓ Buchung in raum_frei sichtbar: 6 von 6 Abfragen
✓ raum_buchen zweimal mit denselben Argumenten: O-108 ist am 2026-11-06 um 08:00 schon für Testgruppe 5658 gebucht.
✓ raum_buchen mit anderem Namen: Fehler: O-108 ist am 2026-11-06 um 08:00 belegt (gebucht von Testgruppe 5658). Frei sind n

8 von 8 Prüfungen bestanden.
```

Valkey:

```
$ kubectl exec deployment/zustand -- valkey-cli keys '*'
sitzung:replika-5658
buchung:O-108:2026-11-06:08:00
```

| Prüfung | Vorher | Was sie grün gemacht hat |
| --- | --- | --- |
| Pods hinter campus-api | ✓ |  |
| Frage → `wartet_auf_bestaetigung` | ✓ |  |
| Sitzung lesen 10-mal | ✗ | Sitzungen in Valkey |
| Zwei gleichzeitige Bestätigungen | ✗ | Sitzungen in Valkey und die Sperre |
| Werkzeugergebnisse im Checkpoint | ✗ | Sitzungen in Valkey können von beiden gelesen werden |
| Buchung in `raum_frei` sichtbar | ✗ | Sitzungen und Buchungen in Valkey |
| `raum_buchen` zweimal, gleiche Argumente | ✗ | Idempotenz für den Werkzeugaufruf |
| `raum_buchen` mit anderem Namen | ✓ |  |

#### 2-3-2

Ohne Sperre würde das Tool 2x aufgerufen werden (was zumindest bei idempotenz kein problem wäre), aber danach auch jeweils noch das Modell, was Rechenzeit verschwendet und zum Lost-Update Problem führt, weil nur der letzte Aufruf dann gewinnt.

Falls ein Pod failed, der gerade die Sperre hat, kann er sie nicht mehr auflösen, daher gibt es den Timeout, der länger ist als eine normale Anfrage sein sollte, um in solchen Fällen die Sitzung nicht für immer zu sperren.

#### 2-3-3

Da diese Namen-Slot Kombination nicht sehr häufig auftritt, ist davon auszugehen, dass ein 2. Aufruf mit der gleichen Kombination ein Duplikat ist, das auf Systemfehler/Replikas zurückzuführen ist. Wollen aber 2 Menschen mit dem gleichen Namen den gleichen Slot buchen wird das System beiden sagen, dass sie Erfolg hatten. Ein Schlüssel aus der Tool-Call-Id löst das, da dieser Sitzungsspezifisch ist, und durch Valkey in allen Replikas verfügbar.

#### 2-3-4

`ReadWriteOnce` erlaubt schreiben von einem Node, wenn eine Replika auf einem anderen Node landet, kann sie die Volume nicht mounten und startet nicht. Man bräuchte ein geteiltes Filesystem von allen Nodes und hat dann aber mit file-sync Problemen zu kämpfen.

## 3

### 3-1

#### 3-1-1

*Löschen beider API-Pods während die Session auf eine Bestätigung wartet.*

Bestätigung funktioniert auch danach, die Pods machen einfach da weiter, wo sie aufgehört haben. Der Beobachter meldet aber einige Verbindungsausfälle während die Pods neustarten, die auch der User merken würde.

*Löschen von Valkey im selben Zustand.*

Auch hier passiert nichts schlimmes, sobald Valkey wieder da ist, geht es weiter, da der Zustand durchs PVC mit append-only gespeichert ist.

#### 3-1-2

*Direktes/Hartes Löschen eines Pods, während er arbeitet.*

Der Client bekommt einen Verbindungs-Abbruch Fehler. Der Checkpoint wird nach jedem Schritt gespeichert, deshalb geht der Schritt verloren, der gerade lief. Bei einer neuen Sitzung gab es noch gar keinen Checkpoint, die Sitzung existiert dann nicht. Die Sperre wurde nicht freigegeben, deshalb antwortet jede weitere Anfrage bis zum Ablauf der TTL (180 s) mit `409`. Danach setzt `--fortsetzen` am letzten Checkpoint fort, ohne das Werkzeug erneut aufzurufen. Bei der neuen Sitzung gibt es nichts fortzusetzen, die Frage muss neu gestellt werden.

Der Beobachter merkt nichts, weil der zweite Pod weiter antwortet. Ein User sieht einen Fehler, ist dann bis zu 3 Minuten gesperrt und muss danach selbst fortsetzen oder neu fragen.

### 3-2

#### 3-2-1

*Herabsetzung des Speicherlimits.*

Mit dem alten Pod passiert nichts. Der neue Pod stirbt beim Laden, wird danach neugestartet und stirbt erneut, landet also in einem Crash-Loop.

Der Beobachter bekommt das nicht mit, der User auch nicht. Stirbt der Pod  allerdings durch einen Fehler ebenfalls wird nichts mehr beantwortet werden.

#### 3-2-2

*Erhöhung des Limits auf `2304Mi`, dann auf `2688Mi`.*

Auf meinem Gerät hat auch `2304Mi` nicht gereicht, da `anon` bereits zu Beginn etwa 2,5GiB belegt hat. Mit `2688Mi` hat die Reproduktion dann geklappt.

Der Memory-Anteil unter `file` sind Caches von Dateien, die das Programm einliest, hier die Model-Weights. Bei Knappheit können diese auch wieder aus dem Memory geworfen werden. Der Rest unter `anon` wird von der App selbst angelegt, bspw. der KV-Cache und können nicht ausgelagert werden. Wenn dieser Anteil bereits zu Beginn 1GiB überschreitet, kann der Pod trotzdem nicht starten. In meinem Fall hier ist er wie oben beschrieben sogar zu groß für `2304Mi`. Vermutlich werden hier die Weights doch nochmal anders Verarbeitet, sodass sie nicht einfach ausgelagert werden können.

Unter Last wachsen dann diese `anon`-Teile durch Population von Caches und Buffern weiter an, sodass das Limit, das bereits knapp war, überschritten wird.

Durch das Rolling-Update bekommt ein User davon im ersten Fall nichts mit, die Pods werden einfach nur nie ready, und die alten laufen weiter. Im zweiten Fall merkt der Nutzer Fehler, bis der Pod wieder gestartet ist.
Der Beobachter bekommt das allerdings nicht mit, da die API (und deren health endpoint) weiterhin verfügbar ist.

### 3-3

*Rollout von einem neuen Image.*

Zu Beginn antwortet 1.0, dann gibt es eine Phase von gemischten Antworten von 1.0 und 1.1, sowie einigen timeouts und `connection refused` errors. Dann antwortet nur noch 1.1. Die laufende Frage wird fertig beantwortet, von 1.0. Dieser Pod ist zu dem Zeitpunkt schon aus dem Verkehr gezogen.

- `maxSurge: 1`, `maxUnavailable: 0` → Pod wird erst beendet wenn der neue ready ist. Daher gibt es immer mindestens 2 Pods und die Übergangsphase.
- Readiness-Probe → Sorgt dafür, dass der Pod erst Traffic bekommt, wenn sein `/bereit` endpunkt 200 liefert. Andernfalls gäbe es Fehler, da Pods während ihrer Initialisierung bereits Anfragen erhalten.
- `terminationGracePeriodSeconds: 120` → Erlaubt dem Pod seine Anfrage noch bis zum Ende zu beantworten. Wäre dieser Wert kleiner, würde k8s mit hoher Wahrscheinlichkeit laufende Fragen (die meist länger dauern als klassische Anfragen) als Schutz gegen Aufhängungen abbrechen.

## 4

### 4-1

- **Rechner:** Apple M2, 8 Kerne, 16 GB RAM, macOS 27.2.1
- **Docker Desktop:** 8 Kerne, 7,65 GiB RAM
- **Strom:** Akku, Low Power Mode aus
- **llama-server:** `--ctx-size 16384 --parallel 4 --threads 4 --cache-ram 512`, Limits 4 CPU / 4Gi
- Keine weiteren Programme offen.

| Messung                      | TTFT p50 | TTFT p90 | TPOT p50 | TPOT p90 | Gesamtdurchsatz | Prompt-Token | davon Cache |
| ---------------------------- | -------- | -------- | -------- | -------- | --------------- | ------------ | ----------- |
| kurz, 1 parallel             | 0,437 s  | 0,473 s  | 35,0 ms  | 35,3 ms  | 26,2 tok/s      | 67           | 32          |
| kurz, 4 parallel             | 1,736 s  | 2,685 s  | 66,2 ms  | 67,4 ms  | 48,9 tok/s      | 67–68        | 0–32        |
| echt, 1 parallel             | 0,966 s  | 0,969 s  | 26,6 ms  | 27,0 ms  | 17,3 tok/s      | 1644         | 1628        |
| echt, 1 parallel, ohne Cache | 23,041 s | 23,053 s | 26,3 ms  | 26,4 ms  | 1,4 tok/s       | 1644         | 0           |
| echt, 4 parallel             | 3,295 s  | 70,843 s | 68,3 ms  | 70,3 ms  | 4,7 tok/s       | 1644–1645    | 3–1628      |

### 4-2

|             | TTFT p50                       | TPOT p50       | Gesamtdurchsatz   |
| ----------- | ------------------------------ | -------------- | ----------------- |
| kurz, 1 → 4 | 0,44 → 1,74 s                  | 35 → 66 ms     | 26,2 → 48,9 tok/s |
| echt, 1 → 4 | 0,97 → 3,3 s (Runde 1: 70,8 s) | 26,6 → 68,3 ms | 17,3 → 4,7 tok/s  |

**Kurze Frage:** Die Anfragen werden durch Batching gebündelt. Man spart sich dabei das Laden der Gewichte, die pro Schritt nur einmal geladen werden müssen, weshalb der Gesamtdurchsatz steigt. Einzelne Anfragen werden durch das Teilen der CPU allerdings verlangsamt (TPOT steigt), und die rechenintensiven Prefills müssen sich auch die CPU teilen, weshalb die TTFT fast linear mit den Anfragen steigt.

**Echte Frage:** Der Gesamtdurchsatz von 4,7 tok/s entsteht fast nur durch Runde 1. Bezieht man nur Runde 2 und 3 ein, kommen 4 × 33 Token in 5,64 s heraus, also ca. 23 tok/s. Das ist mehr als bei 1 parallel (17,3), aber der Gewinn ist kleiner als bei der kurzen Frage. Auch mit Cache bleibt bei 4 Slots pro Anfrage noch Prefill zu rechnen (TTFT 3,2 s statt 0,97 s), und die TPOT steigt stärker (×2,6). Bei 1644 Token Kontext pro Slot liest jeder Decode-Schritt zusätzlich viel KV-Cache.

**Langsame erste Runde:** Den Prompt hatte nur ein Slot im Cache, nämlich der aus dem Warmlauf. Die anderen drei mussten je ca. 1640 Token gleichzeitig vorrechnen. Das sind ca. 4900 Token bei 73 tok/s, also ca. 67 s, passend zur gemessenen TTFT von 70 s. Ab Runde 2 haben alle Slots den Prompt im Cache.

## 5

*Wo liegt jetzt welcher Zustand eures Systems (Checkpoints, Memory, Buchungen, KV-Cache, Modellgewichte), und was geht verloren, wenn welcher Pod stirbt?*

Checkpoints, Memory, und Buchungen in Valkey, das auch mit der Festplatte synchronisiert sind. Diese Zustände gehen nicht verloren. Die Weights des Modell sind ebenfalls auf der Festplatte. Nur laufende Anfragen, sowie der KV-Cache sind nicht persistent gespeichert und gehen verloren, wenn der jeweilige API-Pod bzw. Modell-Pod stirbt.

*Valkey läuft mit einer Replika. Was heißt das für die Verfügbarkeit eures Systems, und was würdet ihr in Produktion stattdessen nehmen?*

Damit wird Valkey zum single point of failure. Besser wären mehrere Instanzen mit bspw. Sentinel zur Überwachung. Man hat dann aber das Problem, dass man den State über alle Replikas synchronisieren muss, bzw dass Updates verloren gehen.

*Warum kann kein verteiltes System garantieren, dass `raum_buchen` genau einmal ausgeführt wird? Welche Garantie gebt ihr stattdessen?*

Es ist für den Aufrufer im Fehlerfall nicht möglich zu unterscheiden, ob die Anfrage nicht angekommen ist, oder ausgeführt wurde und nur nicht beantwortet wurde. Man kann daher nur sicherstellen, dass ein erneuter Aufruf das gleiche Ergebnis zur Folge hat, und keine Schäden anrichtet (Idempotenz). 

*Nach welchem Signal würdet ihr `campus-api` skalieren, nach welchem den Model Server? Warum ist die CPU-Auslastung für den Model Server ein schlechtes Signal (VL 10)?*

**Campus-API:** Nach gleichzeitigen Anfragen in Verbindung mit der Auslastung des Modell-Servers. Es bringt wenig, die API zu skalieren, wenn das Modell nicht hinterherkommt, und die CPU-Auslastung der API ist auch nicht sehr aussagekräftig, da die API meist auf das Modell wartet. Stauende Anfragen sind hier das beste Mittel um Bedarf zu erkennen.

**Modell-Server:** Auch hier wieder nach gleichzeitigen Anfragen, bzw der Länge der Warteschlange. Llama skaliert direkt auf die gesamte CPU und lastet sie bereits bei einer Anfrage voll aus, deswegen bringt die Auslastung hier wieder wenig Aussagekraft.

## Z

### Z-2


Messreihe mit `messen/signal.py` (Rohdaten: [`signal-messung.tsv`](../content-ex-4/messen/signal-messung.tsv)).

![Warteschlange und CPU-Auslastung von llama-server bei 1, 4 und 8 parallelen Anfragen](img/ex-4-signal.png)

| parallel | processing max | deferred max | CPU-Kerne Mittel | TTFT p50 | TTFT p90 | TPOT p50 | Gesamtdurchsatz |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 3,71 | 0,454 s | 0,459 s | 42,5 ms | 22,3 tok/s |
| 4 | 4 | 0 | 3,71 | 1,810 s | 1,902 s | 77,2 ms | 43,2 tok/s |
| 8 | 4 | 4 | 3,76 | 7,188 s | 13,955 s | 72,3 ms | 43,7 tok/s |

### Z-3

Die CPU ist praktisch von Anfang an voll, bereits eine einzelne Anfrage nutzt alle Kerne aus. Die Warteschlange wächst wenn alle Slots belegt sind. Bei 4 Slots passiert das erst im letzten Test, wenn 8 Anfragen gleichzeitig rein kommen. Die 2. Hälfte der Anfragen kann dann erst beantwortet werden wenn die erste Runde durch ist. Die TTFT steigt wie in Teil 4 mit der anzahl der Requests durch die Teilung der Kerne beim Prefill. Sobald Anfragen in der Warteschlange landen kommt auch noch die Bearbeitungszeit der vorherigen Anfragen drauf.

Ein Autoscaling sollte triggern, wenn im Durchschnitt mindestens 0,5 Anfragen in der Warteschlange sind, in diesem Fall ist der Modell-Server den großteil der Zeit überfordert, und es handelt sich nicht um Ausreißer.

### Z-4

> siehe [80-hpa.yaml](../content-ex-4/k8s/80-hpa.yaml)

K8s hat keine Möglichkeit, diese Metrik auszulesen, ohne einen service, der die Metrik vom llama server abfragt und K8s über die K8s API zur Verfügung stellt.
